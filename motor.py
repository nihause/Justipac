# -*- coding: utf-8 -*-
"""Compactação e extração de ZIP e RAR, sem interface.

Na extração de RAR, o UnRAR só descompacta e devolve os bytes. Quem escolhe o caminho e
grava em disco é este módulo, porque versões antigas do UnRAR aceitam arquivos maliciosos
que gravam fora da pasta de destino.
"""
import os
import re
import shutil
import subprocess
import threading
import time
import zipfile
import zlib
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import pyzipper
import rarfile

BLOCO = 1024 * 1024
NIVEIS = {"Rápido": (1, "-m1"), "Normal": (6, "-m3"), "Máximo": (9, "-m5")}
PASTA = Path(__file__).resolve().parent
RESERVADOS = re.compile(r"^(con|prn|aux|nul|com[0-9]|lpt[0-9])(\.|$)", re.I)


class Erro(Exception):
    """Erro com mensagem pronta para mostrar ao usuário."""


class SenhaNecessaria(Erro):
    pass


class Cancelado(Exception):
    pass


@dataclass
class Item:
    nome: str
    tamanho: int
    pasta: bool
    data: datetime | None
    cifrado: bool
    crc: int | None
    atalho: bool
    origem: object


class Controle:
    """Progresso e cancelamento de uma operação."""

    def __init__(self, progresso=lambda pct, texto: None):
        self._progresso = progresso
        self._parar = threading.Event()
        self._processo = None
        self._ultimo = None

    def cancelar(self):
        self._parar.set()
        p = self._processo
        if p and p.poll() is None:
            p.kill()

    def acompanhar(self, processo):
        self._processo = processo
        if self._parar.is_set():
            processo.kill()

    def verificar(self):
        if self._parar.is_set():
            raise Cancelado()

    def avisar(self, feito, total, texto):
        self.verificar()
        estado = (min(100, int(feito * 100 / total)) if total else 0, texto)
        if estado != self._ultimo:
            self._ultimo = estado
            self._progresso(*estado)


# ---------------------------------------------------------------- utilidades

def _executavel(nome):
    for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)")):
        if base:
            caminho = Path(base, "WinRAR", nome)
            if caminho.is_file():
                return str(caminho)
    return None


def unrar():
    """O que vem com o programa. O do WinRAR instalado pode ser antigo e só serve de reserva."""
    proprio = PASTA / "unrar" / "UnRAR.exe"
    return str(proprio) if proprio.is_file() else _executavel("UnRAR.exe")


def pode_criar_rar():
    return _executavel("Rar.exe") is not None


def _abrir_processo(args):
    return subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)


def tipo_do_arquivo(caminho):
    """Identifica pelo conteúdo, não pela extensão."""
    try:
        with open(caminho, "rb") as f:
            inicio = f.read(8)
        if inicio.startswith(b"Rar!\x1a\x07"):
            return "rar"
        if zipfile.is_zipfile(caminho):
            return "zip"
    except OSError as e:
        raise Erro(f"Não foi possível abrir {Path(caminho).name}: {e.strerror}") from e
    return None


def _caminho_livre(caminho):
    caminho, n, livre = Path(caminho), 1, Path(caminho)
    while livre.exists():
        livre = caminho.with_name(f"{caminho.name} ({n})")
        n += 1
    return livre


def _partes_seguras(nome):
    """Converte o nome interno em partes de caminho que nunca saem da pasta de destino."""
    if re.match(r"^([\\/]|[A-Za-z]:)", nome):
        raise Erro(f"Arquivo recusado por segurança: contém o caminho absoluto \"{nome}\".")
    partes = []
    for parte in re.split(r"[\\/]+", nome):
        if parte in ("", "."):
            continue
        if parte == "..":
            raise Erro(f"Arquivo recusado por segurança: \"{nome}\" tenta sair da pasta de destino.")
        parte = re.sub(r'[<>:"|?*\x00-\x1f]', "_", parte).rstrip(" .") or "_"
        partes.append("_" + parte if RESERVADOS.match(parte) else parte)
    return partes


def _renomear(origem, destino):
    # O antivírus pode segurar o arquivo por um instante logo depois da gravação.
    for tentativa in range(10):
        try:
            os.replace(origem, destino)
            return
        except PermissionError:
            if tentativa == 9:
                raise
            time.sleep(0.3)


# ---------------------------------------------------------------- compactar

def _levantar(origens):
    """Lista de (caminho, nome interno, é pasta, tamanho)."""
    itens = []

    def falhou(e):
        raise e

    for origem in origens:
        origem = Path(origem)
        if origem.is_dir():
            for raiz, pastas, arquivos in os.walk(origem, onerror=falhou):
                raiz = Path(raiz)
                itens.append((raiz, raiz.relative_to(origem.parent).as_posix(), True, 0))
                for a in arquivos:
                    c = raiz / a
                    itens.append((c, c.relative_to(origem.parent).as_posix(), False, c.stat().st_size))
        else:
            itens.append((origem, origem.name, False, origem.stat().st_size))
    return itens


def compactar(origens, destino, nivel="Normal", senha="", controle=None):
    controle = controle or Controle()
    origens = [Path(os.path.abspath(o)) for o in origens]
    destino = Path(os.path.abspath(destino))
    formato = destino.suffix.lower().lstrip(".")
    if formato not in ("zip", "rar"):
        raise Erro("O nome do arquivo precisa terminar em .zip ou .rar.")
    if not origens:
        raise Erro("Adicione pelo menos um arquivo ou pasta.")
    if senha == "-":
        raise Erro("Escolha outra senha.")
    vistos = set()
    for o in origens:
        if not o.exists():
            raise Erro(f"Não encontrado: {o}")
        if not o.name:
            raise Erro("Não é possível compactar uma unidade inteira. Escolha uma pasta.")
        if o.name.lower() in vistos:
            raise Erro(f"Há dois itens chamados \"{o.name}\". Renomeie um deles ou compacte separadamente.")
        vistos.add(o.name.lower())
        if o == destino:
            raise Erro("O arquivo de saída não pode ser um dos arquivos de entrada.")
        if o.is_dir() and destino.is_relative_to(o):
            raise Erro("Salve o arquivo compactado fora da pasta que está sendo compactada.")

    parcial = _caminho_livre(destino.with_name(f"{destino.stem}.parcial.{formato}"))
    # O Rar.exe acrescenta a extensão quando o nome não termina em .rar.
    if parcial.suffix.lower() != f".{formato}":
        parcial = destino.with_name(f"{destino.stem}.parcial{time.time_ns()}.{formato}")
    try:
        if formato == "zip":
            _criar_zip(origens, parcial, nivel, senha, controle)
        else:
            _criar_rar(origens, parcial, nivel, senha, controle)
        controle.verificar()
        _renomear(parcial, destino)
    except OSError as e:
        raise Erro(f"{e.strerror or e}: {e.filename or destino}") from e
    finally:
        parcial.unlink(missing_ok=True)
    return destino


def _criar_zip(origens, parcial, nivel, senha, controle):
    itens = _levantar(origens)
    total, feito = sum(i[3] for i in itens), 0
    opcoes = dict(compression=zipfile.ZIP_DEFLATED, compresslevel=NIVEIS[nivel][0])
    if senha:
        z = pyzipper.AESZipFile(parcial, "w", encryption=pyzipper.WZ_AES, **opcoes)
        z.setpassword(senha.encode("utf-8"))
        classe_info = z.zipinfo_cls
    else:
        z = zipfile.ZipFile(parcial, "w", **opcoes)
        classe_info = zipfile.ZipInfo
    with z:
        for caminho, nome, pasta, tamanho in itens:
            controle.avisar(feito, total, nome)
            info = classe_info.from_file(caminho, nome, strict_timestamps=False)
            if pasta:
                info.compress_type = zipfile.ZIP_STORED
                z.writestr(info, b"")
                continue
            info.compress_type = zipfile.ZIP_DEFLATED
            # O nome do atributo muda entre o pyzipper e o zipfile do Python 3.13 em diante.
            setattr(info, "_compresslevel" if senha else "compress_level", NIVEIS[nivel][0])
            with open(caminho, "rb") as f, z.open(info, "w", force_zip64=tamanho > 2**31 - 2**20) as s:
                while bloco := f.read(BLOCO):
                    s.write(bloco)
                    feito += len(bloco)
                    controle.avisar(feito, total, nome)


def _criar_rar(origens, parcial, nivel, senha, controle):
    rar = _executavel("Rar.exe")
    if not rar:
        raise Erro("Para criar RAR é preciso ter o WinRAR instalado. Use ZIP ou instale o WinRAR.")
    lista = parcial.with_suffix(".lista")
    try:
        lista.write_text("".join(f"{o}\n" for o in origens), encoding="utf-16")
        args = [rar, "a", "-cfg-", "-ma5", "-ep1", "-y", "-idc", "-scul", NIVEIS[nivel][1]]
        if senha:
            args.append("-hp" + senha)
        args += ["--", str(parcial), "@" + str(lista)]
        p = _abrir_processo(args)
        controle.acompanhar(p)
        resto = b""
        with p.stdout:
            while dados := p.stdout.read1(4096):
                resto = (resto + dados)[-4096:]
                if achados := re.findall(rb"\x08 *(\d{1,3})%", resto):
                    controle.avisar(int(achados[-1]), 100, "Criando o RAR...")
        codigo = p.wait()
        controle.verificar()
        if codigo:
            motivos = {1: "algum arquivo não pôde ser lido, talvez esteja aberto em outro programa",
                       5: "falha ao gravar, verifique o espaço em disco",
                       9: "não foi possível criar o arquivo no destino",
                       10: "nenhum arquivo encontrado"}
            raise Erro(f"O WinRAR não concluiu: {motivos.get(codigo, f'código {codigo}')}.")
    finally:
        lista.unlink(missing_ok=True)


# ---------------------------------------------------------------- listar

def _nome_zip(info):
    # Sem a marca de UTF-8, o Windows em português grava os nomes em cp850.
    nome = info.orig_filename.split("\0")[0]
    if not info.flag_bits & 0x800:
        try:
            nome = nome.encode("cp437").decode("cp850")
        except UnicodeError:
            pass
    return nome


def _data(tupla):
    try:
        return datetime(*tupla[:6])
    except (TypeError, ValueError):
        return None


def _abrir(caminho, senha):
    """Devolve (tipo, objeto aberto, itens)."""
    tipo = tipo_do_arquivo(caminho)
    nome = Path(caminho).name
    if tipo is None:
        raise Erro(f"{nome} não é um ZIP ou RAR válido.")
    try:
        if tipo == "zip":
            z = pyzipper.AESZipFile(caminho)
            itens = [Item(_nome_zip(i), i.file_size, i.is_dir(), _data(i.date_time),
                          bool(i.flag_bits & 1), None, False, i) for i in z.infolist()]
            return tipo, z, itens
        r = rarfile.RarFile(caminho)
        if r.needs_password() and not r.infolist():
            if not senha:
                r.close()
                raise SenhaNecessaria(f"{nome} está protegido por senha.")
            r.setpassword(senha)
        itens = [Item(i.filename, i.file_size or 0, i.is_dir(), _data(i.date_time), i.needs_password(),
                      i.CRC, bool(i.is_symlink() or getattr(i, "file_redir", None)), i)
                 for i in r.infolist()]
        if r.needs_password() and not itens:
            r.close()
            raise SenhaNecessaria("Senha incorreta.")
        return tipo, r, itens
    except rarfile.NeedFirstVolume as e:
        raise Erro("Este RAR é dividido em partes. Abra a primeira parte.") from e
    except (rarfile.RarWrongPassword, rarfile.PasswordRequired) as e:
        raise SenhaNecessaria("Senha incorreta." if senha else f"{nome} está protegido por senha.") from e
    except (rarfile.Error, zipfile.BadZipFile, pyzipper.BadZipFile) as e:
        raise Erro(f"{nome} está danificado ou incompleto. ({e})") from e


def listar(caminho, senha=""):
    _, arq, itens = _abrir(caminho, senha)
    arq.close()
    return itens


# ---------------------------------------------------------------- extrair

def extrair(caminho, pasta_base, senha="", controle=None):
    """Extrai em uma subpasta nova. Devolve (pasta criada, lista de atalhos ignorados)."""
    controle = controle or Controle()
    caminho = Path(os.path.abspath(caminho))
    pasta_base = Path(os.path.abspath(pasta_base))
    tipo, arq, itens = _abrir(caminho, senha)
    parcial = None
    try:
        with arq:
            if any(i.cifrado for i in itens) and not senha:
                raise SenhaNecessaria(f"{caminho.name} está protegido por senha.")
            destinos = _planejar(itens)
            pasta_base.mkdir(parents=True, exist_ok=True)
            total = sum(i.tamanho for i in itens)
            if total > shutil.disk_usage(pasta_base).free:
                raise Erro(f"Espaço insuficiente: são necessários {tamanho_legivel(total)}.")
            nome = re.sub(r"\.part0*1$", "", caminho.stem, flags=re.I).rstrip(" .") or "extraído"
            parcial = _caminho_livre(pasta_base / f"{nome}.parcial")
            parcial.mkdir()
            zona = _ler_zona(caminho)
            fonte = _ler_zip(arq, itens, senha) if tipo == "zip" else _ler_rar(caminho, itens, senha, controle)
            try:
                _gravar(fonte, destinos, parcial, total, zona, controle)
            finally:
                fonte.close()
        final = _caminho_livre(pasta_base / nome)
        _renomear(parcial, final)
        return final, [i.nome for i in itens if i.atalho]
    except OSError as e:
        raise Erro(f"{e.strerror or e}: {e.filename or pasta_base}") from e
    finally:
        # Só apaga a pasta temporária criada aqui. Depois de renomeada ela já não existe.
        if parcial is not None and parcial.exists():
            shutil.rmtree(parcial, ignore_errors=True)


def _planejar(itens):
    """Define o caminho de cada item antes de gravar qualquer coisa, sem nomes repetidos."""
    destinos, usados = {}, set()
    for i in itens:
        partes = _partes_seguras(i.nome)
        if i.atalho or not partes:
            continue
        if not i.pasta:
            original, n = Path(partes[-1]), 1
            while "/".join(partes).lower() in usados:
                partes[-1] = f"{original.stem} ({n}){original.suffix}"
                n += 1
            usados.add("/".join(partes).lower())
        destinos[id(i)] = partes
    return destinos


def _gravar(fonte, destinos, raiz, total, zona, controle):
    pastas, feito = [], 0
    for item, blocos in fonte:
        controle.avisar(feito, total, item.nome)
        partes = destinos.get(id(item))
        if partes is None:
            continue
        alvo = raiz.joinpath(*partes)
        if item.pasta:
            alvo.mkdir(parents=True, exist_ok=True)
            pastas.append((alvo, item.data))
            continue
        alvo.parent.mkdir(parents=True, exist_ok=True)
        with open(alvo, "xb") as f:
            for bloco in blocos:
                f.write(bloco)
                feito += len(bloco)
                controle.avisar(feito, total, item.nome)
        if zona:
            _marcar_zona(alvo, zona)
        _aplicar_data(alvo, item.data)
    for alvo, data in reversed(pastas):
        _aplicar_data(alvo, data)


def _aplicar_data(alvo, data):
    if data:
        try:
            os.utime(alvo, (data.timestamp(),) * 2)
        except (OSError, OverflowError, ValueError):
            pass


def _ler_zona(caminho):
    """Marca do Windows de arquivo baixado da internet."""
    try:
        with open(f"{caminho}:Zone.Identifier", "rb") as f:
            return f.read(4096)
    except OSError:
        return b""


def _marcar_zona(alvo, zona):
    try:
        with open(f"{alvo}:Zone.Identifier", "wb") as f:
            f.write(zona)
    except OSError:
        pass  # Discos sem NTFS não guardam essa marca.


def _ler_zip(z, itens, senha):
    # Outros programas podem ter gravado a senha em cp850 em vez de UTF-8.
    senhas = list(dict.fromkeys([senha.encode("utf-8"), senha.encode("cp850", "replace")])) if senha else [None]

    def abrir(info):
        for n, s in enumerate(senhas):
            try:
                return z.open(info, pwd=s)
            except RuntimeError:
                if n == len(senhas) - 1:
                    raise

    def blocos(item):
        restante = item.tamanho
        try:
            with abrir(item.origem) as f:
                while bloco := f.read(BLOCO):
                    restante -= len(bloco)
                    if restante < 0:
                        raise Erro(f"Arquivo danificado: \"{item.nome}\" é maior do que o declarado.")
                    yield bloco
            if restante:
                raise Erro(f"Arquivo danificado: \"{item.nome}\" está incompleto.")
        except NotImplementedError as e:
            raise Erro(f"\"{item.nome}\" usa um método de compactação não suportado.") from e
        except (RuntimeError, zipfile.BadZipFile, pyzipper.BadZipFile, zlib.error, EOFError) as e:
            if item.cifrado:
                raise SenhaNecessaria("Senha incorreta ou arquivo danificado.") from e
            raise Erro(f"Arquivo danificado em \"{item.nome}\". ({e})") from e

    for item in itens:
        yield item, (() if item.pasta else blocos(item))


def _ler_rar(caminho, itens, senha, controle):
    """O UnRAR devolve o conteúdo de todos os arquivos em sequência, e aqui ele é separado."""
    programa = unrar()
    if not programa:
        raise Erro("Falta o UnRAR. Instale o JustiPac de novo.")
    p = _abrir_processo([programa, "p", "-inul", "-cfg-", "-p" + (senha or "-"), "--", str(caminho)])
    controle.acompanhar(p)
    cifrado = any(i.cifrado for i in itens)

    def falha():
        controle.verificar()
        if cifrado:
            return SenhaNecessaria("Senha incorreta ou arquivo danificado.")
        return Erro("O RAR está danificado, incompleto ou falta alguma das partes.")

    def blocos(item):
        restante, crc = item.tamanho, 0
        while restante:
            bloco = p.stdout.read(min(BLOCO, restante))
            if not bloco:
                raise falha()
            restante -= len(bloco)
            crc = zlib.crc32(bloco, crc)
            yield bloco
        # Em RAR cifrado o CRC gravado é embaralhado, e vale a conferência do próprio UnRAR.
        if item.crc is not None and not item.cifrado and crc != item.crc:
            raise falha()

    try:
        for item in itens:
            yield item, (() if item.pasta or item.atalho else blocos(item))
        if p.stdout.read(1) or p.wait() != 0:
            raise falha()
    finally:
        if p.poll() is None:
            p.kill()
        p.stdout.close()
        p.wait()


def tamanho_legivel(n):
    for unidade in ("B", "KB", "MB", "GB"):
        if n < 1024:
            break
        n /= 1024
    else:
        unidade = "TB"
    return f"{n:.0f} {unidade}" if unidade == "B" else f"{n:.1f} {unidade}".replace(".", ",")
