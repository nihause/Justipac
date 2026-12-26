# -*- coding: utf-8 -*-
"""Monta pacotes/JustiPac-Windows-Setup.exe:  python ferramentas/empacotar.py

Precisa do Inno Setup 6 e de: pip install -r requirements.txt pyinstaller
"""
import hashlib
import shutil
import subprocess
import sys
import winreg
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
import versao  # noqa: E402

SAIDA, TRABALHO = RAIZ / "pacotes", RAIZ / "montagem"
DADOS = [("icones", "icones"), ("unrar", "unrar"), ("LICENCAS.txt", ".")]
SOBRA = ["tkinter", "numpy", "PIL", "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtPdf", "PySide6.QtOpenGL"]


def rodar(*cmd):
    subprocess.run([str(x) for x in cmd], check=True, cwd=RAIZ)


def iscc():
    if achado := shutil.which("iscc"):
        return achado
    chave = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\Inno Setup 6_is1"
    for raiz in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for visao in (winreg.KEY_WOW64_32KEY, winreg.KEY_WOW64_64KEY):
            try:
                with winreg.OpenKey(raiz, chave, 0, winreg.KEY_READ | visao) as k:
                    c = Path(winreg.QueryValueEx(k, "InstallLocation")[0]) / "ISCC.exe"
            except OSError:
                continue
            if c.is_file():
                return c
    raise SystemExit("Falta o Inno Setup 6.")


if __name__ == "__main__":
    compilador = iscc()
    shutil.rmtree(TRABALHO, ignore_errors=True)
    SAIDA.mkdir(exist_ok=True)
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed", "--log-level", "WARN",
           "--name", "JustiPac", "--distpath", TRABALHO / "dist", "--workpath", TRABALHO / "obra", "--specpath", TRABALHO,
           "--icon", RAIZ / "icones" / "justipac.ico"]
    for origem, destino in DADOS:
        cmd += ["--add-data", "%s;%s" % (RAIZ / origem, destino)]
    for modulo in SOBRA:
        cmd += ["--exclude-module", modulo]
    rodar(*cmd, RAIZ / "justipac.py")
    rodar(compilador, "/Qp", "/DVersao=" + versao.NOME_VERSAO, "/DNumero=%s.%d" % (versao.VERSAO, versao.DIST),
          "/DOrigem=%s" % (TRABALHO / "dist" / "JustiPac"), "/DSaida=%s" % SAIDA, RAIZ / "instalador" / "justipac.iss")
    pacote = SAIDA / "JustiPac-Windows-Setup.exe"
    soma = hashlib.sha256(pacote.read_bytes()).hexdigest()
    (SAIDA / "SHA256SUMS.txt").write_text("%s  %s\n" % (soma, pacote.name), encoding="utf-8", newline="\n")
    print("%s  %.1f MB\n%s" % (pacote, pacote.stat().st_size / 1e6, soma))
