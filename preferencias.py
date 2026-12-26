# -*- coding: utf-8 -*-
"""Preferências do usuário em .justipac/config.json."""
import json
import os
from pathlib import Path

ARQUIVO = Path.home() / ".justipac" / "config.json"


def ler():
    try:
        d = json.loads(ARQUIVO.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def mudar(**valores):
    try:
        ARQUIVO.parent.mkdir(parents=True, exist_ok=True)
        tmp = ARQUIVO.with_suffix(".%d.tmp" % os.getpid())
        tmp.write_text(json.dumps({**ler(), **valores}, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, ARQUIVO)
    except OSError:
        pass  # preferência perdida não pode atrapalhar o trabalho
