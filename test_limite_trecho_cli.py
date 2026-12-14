import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest


APP = Path(__file__).with_name("app.py")
DATA = {
    "base": "Depósito fictício",
    "retornar_base": True,
    "entregas": [{"turno": "Manhã", "local": f"Ponto fictício {i}"} for i in range(1, 6)],
}


class LimiteTrechoCliTest(unittest.TestCase):
    def cli(self, *flags, data=DATA):
        return subprocess.run(
            [sys.executable, str(APP), "-", *flags],
            input=json.dumps(data), encoding="utf-8", capture_output=True, timeout=5,
        )

    def test_limite_preserva_ordem_encadeamento_e_retorno(self):
        resultado = self.cli("--entregas-por-trecho", "2", "--turno", "MANHA")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        trechos = json.loads(resultado.stdout)["turnos"]["manha"]
        self.assertEqual([t["entregas"] for t in trechos], [
            ["Ponto fictício 1", "Ponto fictício 2"],
            ["Ponto fictício 3", "Ponto fictício 4"],
            ["Ponto fictício 5"], [],
        ])
        self.assertEqual([t["origem"] for t in trechos], [
            "Depósito fictício", "Ponto fictício 2", "Ponto fictício 4", "Ponto fictício 5",
        ])
        self.assertTrue(trechos[-1]["retorno_base"])
        self.assertEqual(trechos[-1]["destino"], "Depósito fictício")
        padrao = self.cli()
        self.assertEqual(padrao.returncode, 0, padrao.stderr)
        self.assertEqual([len(t["entregas"]) for t in json.loads(padrao.stdout)["turnos"]["manha"]],
                         [4, 1, 0])

    def test_recalcula_resumo_e_csv_e_recusa_limites_invalidos(self):
        flags = ("--entregas-por-trecho", "1")
        resumo = self.cli(*flags, "--resumo")
        self.assertEqual(resumo.returncode, 0, resumo.stderr)
        self.assertEqual(json.loads(resumo.stdout), {
            "total_turnos": 1, "total_entregas": 5, "total_trechos": 6, "total_retornos": 1,
        })
        resultado = self.cli(*flags, "--csv")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        linhas = list(csv.DictReader(io.StringIO(resultado.stdout), delimiter=";"))
        self.assertEqual([linha["trecho"] for linha in linhas], list("123456"))
        self.assertEqual([linha["ordem_no_trecho"] for linha in linhas], ["1"] * 5 + ["0"])
        for valor in ("0", "5", "dois"):
            with self.subTest(valor=valor):
                invalido = self.cli("--entregas-por-trecho", valor)
                self.assertEqual(invalido.returncode, 2)
                self.assertEqual(invalido.stdout, "")

    def test_enderecos_com_barra_vertical_encerram_trecho_sem_perder_entregas(self):
        from urllib.parse import parse_qs, urlsplit

        locations = ["Ponto A", "Edifício fictício | setor B",
                     "Edifício fictício | setor C", "Ponto D", "Ponto E"]
        data = dict(DATA, entregas=[{"turno": "Manhã", "local": local} for local in locations])
        result = self.cli("--entregas-por-trecho", "4", data=data)
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = json.loads(result.stdout)["turnos"]["manha"]
        self.assertEqual([r["entregas"] for r in rows], [
            locations[:2], locations[2:3], locations[3:], [],
        ])
        self.assertEqual([r["origem"] for r in rows],
                         [data["base"], locations[1], locations[2], locations[-1]])
        link_parts = [parse_qs(urlsplit(r["google_maps"]).query) for r in rows]
        self.assertEqual(link_parts[0]["waypoints"], [locations[0]])
        self.assertEqual(link_parts[0]["destination"], [locations[1]])
        self.assertEqual(link_parts[1]["origin"], [locations[1]])
        self.assertEqual(link_parts[1]["destination"], [locations[2]])
        self.assertEqual(link_parts[-1]["destination"], [data["base"]])

        summary = self.cli("--resumo", data=data)
        self.assertEqual(summary.returncode, 0, summary.stderr)
        self.assertEqual(json.loads(summary.stdout), {
            "total_turnos": 1, "total_entregas": 5, "total_trechos": 4, "total_retornos": 1,
        })
