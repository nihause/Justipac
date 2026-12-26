# -*- coding: utf-8 -*-
"""Conferência do programa já empacotado:  JustiPac --autoteste resultado.txt"""
import os
import tempfile
import traceback
from pathlib import Path


def _passos(casa):
    import justipac as J
    import motor
    from PySide6.QtCore import QLibraryInfo, QTranslator
    doc = casa / "Petição.txt"
    doc.write_text("O réu não pagou. " * 500, encoding="utf-8")
    yield "UnRAR próprio", motor.unrar() == str(motor.PASTA / "unrar" / "UnRAR.exe") and Path(motor.unrar()).is_file()
    for ext in ["zip"] + (["rar"] if motor.pode_criar_rar() else []):
        for senha in ("", "sénha 1"):
            a = motor.compactar([doc], casa / ("s%d.%s" % (bool(senha), ext)), senha=senha)
            pasta, _ = motor.extrair(a, casa / "saida", senha)
            yield "%s%s" % (ext, " com senha" if senha else ""), (pasta / doc.name).read_bytes() == doc.read_bytes()
    app = J.preparar([])
    j = J.Janela()
    j.show()
    for escuro in (True, False):
        J.aplicar_tema(escuro)
        app.processEvents()
        yield "janela no %s" % ("escuro" if escuro else "claro"), j.isVisible() and not j.grab().isNull()
    yield "ícones", all((J.visual.PASTA / "icones" / n).is_file() for n in ("justipac.ico", "zip.ico", "rar.ico"))
    import atualizador
    try:
        atualizador.buscar()
        rede = True
    except atualizador.ErroAtualizacao as e:
        rede = "publicada" in str(e)               # respondeu que ainda não há Release
    yield "servidor de atualizações", rede
    yield "tradução", QTranslator().load("qtbase_pt_BR", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath))


def rodar(destino):
    linhas, certo = [], True
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as casa:
        try:
            for nome, passou in _passos(Path(casa)):
                certo = certo and bool(passou)
                linhas.append("%s %s" % ("ok   " if passou else "FALHA", nome))
        except Exception:
            certo = False
            linhas.append("FALHA " + traceback.format_exc())
    Path(destino).write_text("\n".join(linhas) + "\n", encoding="utf-8")
    return 0 if certo else 1
