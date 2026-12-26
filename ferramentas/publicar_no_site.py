# -*- coding: utf-8 -*-
"""Copia a última versão publicada no GitHub para a pasta de downloads de um site.

    python ferramentas/publicar_no_site.py PASTA        por exemplo ...\\download\\items\\justipac

Baixa o instalador, confere o SHA-256 e só então troca os arquivos da pasta.
"""
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import atualizador  # noqa: E402


def gravar(destino, conteudo):
    destino.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=destino.parent)
    with os.fdopen(fd, "wb") as f:
        f.write(conteudo)
    os.replace(tmp, destino)


def main(pasta):
    atualizador.ATUAL = ()                          # aceita qualquer versão publicada
    nova = atualizador.buscar()
    dados = atualizador.baixar(nova).read_bytes()   # já vem conferido
    with atualizador._abrir(atualizador.URL, 15) as r:
        data = json.loads(r.read())["published_at"][:10]
    destino = Path(pasta) / "windows" / nova["nome"]
    gravar(destino, dados)
    gravar(destino.with_name(nova["nome"] + ".info.json"),
           json.dumps({"sha256": nova["sha"], "data": data, "tamanho": len(dados)}).encode())
    gravar(Path(pasta) / "programa.json", json.dumps({
        "nome": "JustiPac", "descricao": "Compactador de ZIP e RAR para Windows.", "versao": nova["versao"],
        "repositorio": atualizador.REPOSITORIO}, ensure_ascii=False, indent=2).encode("utf-8"))
    print("Publicado:", nova["versao"], len(dados), "bytes")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
