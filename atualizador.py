# -*- coding: utf-8 -*-
"""Atualização pelas versões publicadas no GitHub (Releases).

buscar() > baixar(), que confere o SHA-256 > aplicar(), que troca o programa depois que ele fecha e o abre de novo.
As preferências ficam em .justipac, fora da pasta do programa, e não são tocadas.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

from versao import DIST, REPOSITORIO, VERSAO

URL = "https://api.github.com/repos/%s/releases/latest" % REPOSITORIO
PAGINA = "https://rodsoft.com.br/downloads.php#justipac"
CONGELADO = bool(getattr(sys, "frozen", False))


class ErroAtualizacao(Exception):
    """Mensagem já em português, para mostrar ao usuário."""


def tupla(etiqueta):
    """v0.86-d2 -> (0, 86, 0, 2)"""
    m = re.fullmatch(r"v?(\d+)\.(\d+)(?:\.(\d+))?(?:-d(\d+))?", etiqueta.strip())
    return tuple(int(x or 0) for x in m.groups()) if m else ()


ATUAL = tupla("%s-d%d" % (VERSAO, DIST))


PACOTE = "JustiPac-Windows-Setup.exe"


def _abrir(url, espera):
    ped = urllib.request.Request(url, headers={"User-Agent": "JustiPac", "Accept": "*/*"})
    try:
        return urllib.request.urlopen(ped, timeout=espera)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise ErroAtualizacao("Ainda não há versão publicada para baixar.")
        raise ErroAtualizacao("O servidor de atualizações respondeu com o erro %d. Tente mais tarde." % e.code)
    except OSError:
        raise ErroAtualizacao("Não consegui falar com o servidor de atualizações. Confira a internet.")


def buscar():
    """Dicionário da versão nova, ou None se já está na última."""
    with _abrir(URL, 15) as r:
        try:
            d = json.loads(r.read())
        except ValueError:
            raise ErroAtualizacao("Resposta inválida do servidor de atualizações.")
    nova = tupla(str(d.get("tag_name", "")))
    if not nova or nova <= ATUAL:
        return None
    nome = PACOTE
    ativos = {a.get("name"): a for a in d.get("assets", [])}
    if nome not in ativos or "SHA256SUMS.txt" not in ativos:
        raise ErroAtualizacao("Há versão nova, mas ainda sem pacote para este computador. Tente mais tarde.")
    with _abrir(ativos["SHA256SUMS.txt"]["browser_download_url"], 15) as r:
        somas = dict(reversed(x.split(None, 1)) for x in r.read().decode("utf-8").splitlines() if len(x.split(None, 1)) == 2)
    sha = somas.get(nome, "").lower()
    if not re.fullmatch("[0-9a-f]{64}", sha):
        raise ErroAtualizacao("A versão nova não traz a soma de verificação. Por segurança, não vou instalar.")
    return {"versao": "%d.%d" % nova[:2] + (".%d" % nova[2] if nova[2] else "") + (" dist %d" % nova[3] if nova[3] else ""),
            "notas": str(d.get("body") or "").strip(), "nome": nome, "sha": sha,
            "url": ativos[nome]["browser_download_url"], "tamanho": int(ativos[nome].get("size") or 0)}


def baixar(nova, andou=lambda feito, total: True):
    """Baixa e confere. andou() devolve False para desistir."""
    lugar = Path(tempfile.mkdtemp(prefix="justipac-"))
    destino, soma, feito = lugar / nova["nome"], hashlib.sha256(), 0
    try:
        with _abrir(nova["url"], 30) as r, open(destino, "wb") as f:
            while bloco := r.read(1 << 18):
                f.write(bloco)
                soma.update(bloco)
                feito += len(bloco)
                if not andou(feito, nova["tamanho"]):
                    raise ErroAtualizacao("")
        if soma.hexdigest() != nova["sha"]:
            raise ErroAtualizacao("O arquivo baixado não confere com o publicado. Nada foi instalado.")
        return destino
    except ErroAtualizacao:
        shutil.rmtree(lugar, ignore_errors=True)
        raise
    except OSError:
        shutil.rmtree(lugar, ignore_errors=True)
        raise ErroAtualizacao("O download foi interrompido. Tente de novo.")


def aplicar(pacote, alvo=None, pid=None):
    """Deixa o instalador esperando este programa fechar. Quem chama deve fechar em seguida."""
    # As variáveis internas do empacotador não podem passar para a versão nova.
    amb = {k: v for k, v in os.environ.items() if not k.startswith("_PYI_")}
    return subprocess.Popen(
        [str(pacote), "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/DIR=%s" % (alvo or Path(sys.executable).parent),
         "/ESPERAR=%d" % (pid or os.getpid())], close_fds=True, env=amb, creationflags=subprocess.DETACHED_PROCESS)
