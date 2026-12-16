import json
from pathlib import Path
import subprocess
import sys
import unittest


class SemRetornoCli(unittest.TestCase):
    def test_ignora_retorno_configurado_sem_mexer_na_entrada(self):
        data = {"base": "Base ficticia", "retornar_base": True,
                "entregas": [{"turno": "manha", "local": "Local A"},
                             {"turno": "manha", "local": "Local B"}]}

        def run(*opts, catalog=data):
            return subprocess.run(
                [sys.executable, str(Path(__file__).with_name("app.py")), "-",
                 "--entregas-por-trecho", "1", *opts], input=json.dumps(catalog),
                text=True, capture_output=True, encoding="utf-8",
            )

        original = run()
        self.assertEqual(original.returncode, 0, original.stderr)
        baseline = json.loads(original.stdout)
        self.assertTrue(baseline["turnos"]["manha"][-1]["retorno_base"])
        limited = run("--sem-retorno")
        self.assertEqual(limited.returncode, 0, limited.stderr)
        filtered = json.loads(limited.stdout)
        self.assertEqual(filtered["turnos"]["manha"], baseline["turnos"]["manha"][:-1])
        self.assertEqual(filtered["total_trechos"], 2)

        summary = run("--sem-retorno", "--resumo")
        self.assertEqual(summary.returncode, 0, summary.stderr)
        self.assertEqual(json.loads(summary.stdout), {
            "total_turnos": 1, "total_entregas": 2, "total_trechos": 2, "total_retornos": 0,
        })
        csv = run("--sem-retorno", "--csv")
        self.assertEqual(csv.returncode, 0, csv.stderr)
        self.assertEqual(len(csv.stdout.splitlines()), 3)
        invalid = run("--sem-retorno", catalog={**data, "retornar_base": "sim"})
        self.assertEqual(invalid.returncode, 2)
        self.assertFalse(invalid.stdout)

    def test_simula_retorno_sem_alterar_regra_do_arquivo(self):
        data = {"base": "Base ficticia", "retornar_base": False,
                "entregas": [{"turno": "manha", "local": "Local A"}]}

        def run(*opts, catalog=data):
            return subprocess.run(
                [sys.executable, str(Path(__file__).with_name("app.py")), "-", "--resumo", *opts],
                input=json.dumps(catalog), text=True, capture_output=True, encoding="utf-8",
            )

        original = run()
        self.assertEqual(original.returncode, 0, original.stderr)
        simulated = run("--com-retorno")
        self.assertEqual(simulated.returncode, 0, simulated.stderr)
        before = json.loads(original.stdout)
        self.assertEqual(json.loads(simulated.stdout),
                         {**before, "total_trechos": 2, "total_retornos": 1})
        self.assertEqual(run().stdout, original.stdout)
        for rejected in (run("--com-retorno", "--sem-retorno"),
                         run("--com-retorno", catalog={**data, "retornar_base": "sim"})):
            self.assertEqual(rejected.returncode, 2)
            self.assertFalse(rejected.stdout)
