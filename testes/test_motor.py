# -*- coding: utf-8 -*-
"""Testes do motor. Rodar com: python testes/test_motor.py"""
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import motor  # noqa: E402


def retrato(raiz):
    return {p.relative_to(raiz).as_posix(): None if p.is_dir() else p.read_bytes() for p in Path(raiz).rglob("*")}


class Testes(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.t = Path(self._t.name)
        self.p = self.t / "Petição nº 1"
        (self.p / "vazia").mkdir(parents=True)
        (self.p / "ação €😀.txt").write_text("olá\n" * 500, encoding="utf-8")
        (self.p / "b.bin").write_bytes(os.urandom(3_000_000))
        (self.p / "zero.txt").touch()
        self.avulso = self.t / "avulso.txt"
        self.avulso.write_text("x")
        (self.p / "avulso.txt").write_text("outro")

    def tearDown(self):
        self._t.cleanup()

    def sobras(self):
        return [p.name for p in self.t.rglob("*") if "parcial" in p.name]

    def test_ida_e_volta(self):
        for ext in ("zip", "rar"):
            for senha in ("", "sénha 1"):
                for nivel in motor.NIVEIS:
                    with self.subTest(ext=ext, senha=senha, nivel=nivel):
                        a = motor.compactar([self.p, self.avulso], self.t / f"s{bool(senha)}{nivel}.{ext}", nivel, senha)
                        d, _ = motor.extrair(a, self.t / "out", senha)
                        r = retrato(d)
                        self.assertEqual(r.pop("avulso.txt"), b"x")
                        self.assertIn(self.p.name, r)
                        self.assertEqual(retrato(d / self.p.name), retrato(self.p))
        self.assertEqual(self.sobras(), [])

    def test_senha(self):
        for ext in ("zip", "rar"):
            a = motor.compactar([self.p], self.t / f"c.{ext}", senha="certa")
            for s in ("", "errada"):
                with self.subTest(ext=ext, s=s), self.assertRaises(motor.SenhaNecessaria):
                    motor.extrair(a, self.t / "out", s)
        self.assertEqual(self.sobras(), [])

    def test_nao_sobrescreve(self):
        a = motor.compactar([self.avulso], self.t / "n.zip")
        d1, d2 = (motor.extrair(a, self.t / "out")[0] for _ in range(2))
        self.assertEqual((d1.name, d2.name), ("n", "n (1)"))

    def test_caminho_malicioso(self):
        for nome in ("../fora.txt", "..\\fora.txt", "C:/fora.txt", "/fora.txt", "\\\\srv\\x"):
            a = self.t / "mau.zip"
            with zipfile.ZipFile(a, "w") as z:
                z.writestr("ok.txt", "x")
                z.writestr(nome, "x")
            with self.subTest(nome=nome), self.assertRaises(motor.Erro):
                motor.extrair(a, self.t / "out")
        self.assertFalse((self.t / "out").exists())

    def test_nomes_perigosos(self):
        self.assertEqual(motor._partes_seguras("a/x.txt:fluxo"), ["a", "x.txt_fluxo"])
        self.assertEqual(motor._partes_seguras("nul.txt"), ["_nul.txt"])

    def test_danificado(self):
        for ext in ("zip", "rar"):
            a = motor.compactar([self.p], self.t / f"d.{ext}")
            b = bytearray(a.read_bytes())
            b[len(b) // 2] ^= 0xFF
            a.write_bytes(b)
            with self.subTest(ext=ext), self.assertRaises(motor.Erro):
                motor.extrair(a, self.t / "out")
        self.assertEqual(self.sobras(), [])

    def test_rar_variantes(self):
        rar = motor._executavel("Rar.exe")
        (self.p / "copia.bin").write_bytes((self.p / "b.bin").read_bytes())
        for nome, op in (("vol", ["-ma5", "-v1m"]), ("rar4", ["-ma4", "-s"]), ("solido", ["-ma5", "-s"]),
                         ("so_conteudo", ["-ma5", "-pabc"]), ("rar4senha", ["-ma4", "-hpabc"])):
            subprocess.run([rar, "a", "-cfg-", "-ep1", "-inul", *op, str(self.t / f"{nome}.rar"), str(self.p)], check=True)
            a = self.t / (f"{nome}.part1.rar" if nome == "vol" else f"{nome}.rar")
            with self.subTest(nome=nome):
                d, _ = motor.extrair(a, self.t / "out", "abc" if any("abc" in o for o in op) else "")
                self.assertEqual(d.name, nome)
                self.assertEqual(retrato(d / self.p.name), retrato(self.p))
        with self.assertRaises(motor.Erro):
            motor.extrair(self.t / "vol.part2.rar", self.t / "out")
        (self.t / "vol.part2.rar").unlink()
        with self.assertRaises(motor.Erro):
            motor.extrair(self.t / "vol.part1.rar", self.t / "out")

    def test_rar_com_referencia(self):
        # Arquivos idênticos gravados como referência não vêm com conteúdo: precisam ser informados.
        rar = motor._executavel("Rar.exe")
        (self.p / "copia.bin").write_bytes((self.p / "b.bin").read_bytes())
        subprocess.run([rar, "a", "-cfg-", "-ep1", "-inul", "-ma5", "-oi", str(self.t / "ref.rar"), str(self.p)], check=True)
        d, ignorados = motor.extrair(self.t / "ref.rar", self.t / "out")
        self.assertEqual(len(ignorados), 1)
        self.assertEqual((d / self.p.name / "b.bin").exists() + (d / self.p.name / "copia.bin").exists(), 1)

    def test_cancelar(self):
        for ext in ("zip", "rar"):
            c = motor.Controle(lambda *_: c.cancelar())
            with self.subTest(ext=ext), self.assertRaises(motor.Cancelado):
                motor.compactar([self.p], self.t / f"x.{ext}", controle=c)
            self.assertFalse((self.t / f"x.{ext}").exists())
        a = motor.compactar([self.p], self.t / "y.rar")
        c2 = motor.Controle(lambda *_: c2.cancelar())
        with self.assertRaises(motor.Cancelado):
            motor.extrair(a, self.t / "out", controle=c2)
        self.assertEqual(self.sobras(), [])

    def test_marca_da_internet(self):
        a = motor.compactar([self.avulso], self.t / "z.zip")
        Path(f"{a}:Zone.Identifier").write_text("[ZoneTransfer]\nZoneId=3\n")
        d, _ = motor.extrair(a, self.t / "out")
        self.assertIn("ZoneId=3", Path(f"{d / 'avulso.txt'}:Zone.Identifier").read_text())

    def test_destino_invalido(self):
        with self.assertRaises(motor.Erro):
            motor.compactar([self.p], self.p / "dentro.zip")
        with self.assertRaises(motor.Erro):
            motor.compactar([self.avulso, self.p / "avulso.txt"], self.t / "dup.zip")


if __name__ == "__main__":
    unittest.main()
