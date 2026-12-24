"""Regressões de privacidade e integridade com dados inteiramente fictícios."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent


def cli(*args, data=None):
    return subprocess.run([sys.executable, str(ROOT / "app.py"), *args],
                          input=data, capture_output=True, timeout=3)


class PrivacidadeTests(unittest.TestCase):
    def erro_privado(self, resultado):
        self.assertEqual((resultado.returncode, resultado.stdout), (2, b""))
        self.assertNotIn(b"PRIVADO_FICTICIO", resultado.stderr)
        self.assertNotIn(b"Traceback", resultado.stderr)

    def test_chaves_caminhos_e_utf8(self):
        self.erro_privado(cli("-", "--resumo", data=b'{"PRIVADO_FICTICIO":1,"PRIVADO_FICTICIO":2}'))
        self.erro_privado(cli("PRIVADO_FICTICIO/ausente.json", "--resumo"))
        self.erro_privado(cli("-", "--resumo", data=b'\xffPRIVADO_FICTICIO'))

    @unittest.skipUnless(hasattr(os, "mkfifo"), "POSIX")
    def test_arquivos_especiais(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            fifo = root / "PRIVADO_FICTICIO"
            os.mkfifo(fifo)
            source = root / "entrada.json"
            source.write_bytes(b'{"base":"A","entregas":[]}')
            link = root / "link"
            link.symlink_to(source)
            for path in (fifo, root, link):
                self.erro_privado(cli(str(path), "--resumo"))
            self.assertEqual(source.read_bytes(), b'{"base":"A","entregas":[]}')

    def test_controles_e_utf8_estrito(self):
        for field in ("base", "turno", "local"):
            for char in ("\x00", "\x1b", "\x7f", "\x85"):
                data = {"base": "A", "entregas": [{"turno": "T", "local": "B"}]}
                target = data if field == "base" else data["entregas"][0]
                target[field] += char + "PRIVADO_FICTICIO"
                self.erro_privado(cli("-", "--csv", data=json.dumps(data).encode()))
        self.erro_privado(cli("-", data=json.dumps({"base":"A","entregas":[]}).encode("utf-16")))

    def test_limites_exatos(self):
        doc = b'{"base":"A","entregas":[]}'
        for size in (999_999, 1_000_000, 1_000_001):
            result = cli("-", "--validar", data=doc.ljust(size))
            self.assertEqual(result.returncode, 0 if size <= 1_000_000 else 2)
        for n in (499, 500, 501):
            doc = {"base": "A", "entregas": [{"turno": "T", "local": f"B{i}"} for i in range(n)]}
            result = cli("-", "--resumo", data=json.dumps(doc).encode())
            self.assertEqual(result.returncode, 0 if n <= 500 else 2)
            if n <= 500:
                self.assertEqual(json.loads(result.stdout)["total_entregas"], n)
