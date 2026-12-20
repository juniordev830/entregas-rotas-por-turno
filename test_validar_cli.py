import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def executar(*args, entrada=None):
    return subprocess.run([sys.executable, str(ROOT / "app.py"), *args],
                          cwd=ROOT, input=entrada, capture_output=True)


class ValidarCliTests(unittest.TestCase):
    def test_valida_arquivo_e_stdin_sem_relatorio(self):
        arquivo = ROOT / "exemplo.json"
        antes = arquivo.read_bytes()
        for args, entrada in [(("exemplo.json",), None), (("-",), antes)]:
            with self.subTest(args=args):
                r = executar(*args, "--validar", entrada=entrada)
                self.assertEqual((r.returncode, r.stdout, r.stderr), (0, b"", b""))
        self.assertEqual(arquivo.read_bytes(), antes)

    def test_valida_entrega_fora_do_turno_selecionado(self):
        entrada = (b'{"base":"Deposito","entregas":['
                   b'{"turno":"manha","local":"Porta A"},'
                   b'{"turno":"tarde","local":""}]}')
        r = executar("-", "--validar", "--turno", "manha", entrada=entrada)
        self.assertEqual((r.returncode, r.stdout), (2, b""))
        self.assertIn(b"Erro nos dados", r.stderr)

    def test_nao_combina_validacao_e_exportacao(self):
        for formato in ("--csv", "--resumo", "--resumo-csv"):
            with self.subTest(formato=formato):
                r = executar("exemplo.json", "--validar", formato)
                self.assertEqual((r.returncode, r.stdout), (2, b""))
                self.assertIn(formato.encode(), r.stderr)
