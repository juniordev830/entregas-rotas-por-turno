import json
import subprocess
import sys
import unittest
from pathlib import Path

APP = Path(__file__).with_name("app.py")
DADOS = {
    "base": "Depósito fictício",
    "retornar_base": True,
    "entregas": [
        {"turno": "Manhã", "local": f"Destino fictício {i}"} for i in range(1, 6)
    ] + [{"turno": "Tarde", "local": "Destino fictício 6"}],
}


class ResumoCliTest(unittest.TestCase):
    def executar(self, *args):
        return subprocess.run(
            [sys.executable, str(APP), "-", *args], input=json.dumps(DADOS),
            capture_output=True, encoding="utf-8", timeout=5,
        )

    def test_resumo_inclui_apenas_totais_e_conta_retornos_separadamente(self):
        output = self.executar("--resumo")
        self.assertEqual(output.returncode, 0, output.stderr)
        self.assertEqual(json.loads(output.stdout), {
            "total_turnos": 2,
            "total_entregas": 6,
            "total_trechos": 5,
            "total_retornos": 2,
        })

    def test_resumo_nao_produz_csv_detalhado_quando_as_duas_opcoes_fornecidas(self):
        output = self.executar("--resumo", "--csv")
        self.assertEqual(output.returncode, 2)
        self.assertEqual(output.stdout, "")
