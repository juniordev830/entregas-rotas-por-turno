import csv
import io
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
        {"turno": "Manhã", "local": "Local fictício A"},
        {"turno": "Tarde", "local": "Local fictício B"},
        {"turno": "MANHA", "local": "Local fictício C"},
    ],
}


class TurnoCliTest(unittest.TestCase):
    def executar(self, *args, dados=DADOS):
        return subprocess.run(
            [sys.executable, str(APP), "-", *args], input=json.dumps(dados),
            capture_output=True, encoding="utf-8", timeout=5,
        )

    def test_recorta_turno_sem_alterar_trechos_ou_ordem(self):
        todos = json.loads(self.executar().stdout)
        saida = self.executar("--turno", " MANHÃ ")
        self.assertEqual(saida.returncode, 0, saida.stderr)
        self.assertEqual(json.loads(saida.stdout), {
            "turnos": {"manha": todos["turnos"]["manha"]}, "total_trechos": 2,
        })
        self.assertNotIn("Local fictício B", saida.stdout)

    def test_grafia_tipografica_maiuscula_nao_divide_o_turno(self):
        dados = {**DADOS, "entregas": [
            DADOS["entregas"][0],
            DADOS["entregas"][1],
            {"turno": "𝐌𝐀𝐍𝐇𝐀", "local": "Local fictício C"},
        ]}
        for selecao in ("manhã", "𝐌𝐀𝐍𝐇𝐀"):
            with self.subTest(selecao=selecao):
                resumo = self.executar("--resumo", "--turno", selecao, dados=dados)
                self.assertEqual(resumo.returncode, 0, resumo.stderr)
                self.assertEqual(json.loads(resumo.stdout), {
                    "total_turnos": 1, "total_entregas": 2,
                    "total_trechos": 2, "total_retornos": 1,
                })
        relatorio = json.loads(self.executar(dados=dados).stdout)
        self.assertEqual(list(relatorio["turnos"]), ["manha", "tarde"])
        self.assertEqual(relatorio["turnos"]["manha"][0]["entregas"],
                         ["Local fictício A", "Local fictício C"])
        self.assertEqual(relatorio["turnos"]["manha"][1]["origem"], "Local fictício C")

    def test_combina_com_resumo_ou_csv(self):
        resumo = self.executar("--resumo", "--turno", "tarde")
        self.assertEqual(resumo.returncode, 0, resumo.stderr)
        self.assertEqual(json.loads(resumo.stdout), {
            "total_turnos": 1, "total_entregas": 1, "total_trechos": 2, "total_retornos": 1,
        })
        planilha = self.executar("--csv", "--turno", "tarde")
        self.assertEqual(planilha.returncode, 0, planilha.stderr)
        linhas = list(csv.DictReader(io.StringIO(planilha.stdout), delimiter=";"))
        self.assertEqual([(r["turno"], r["local"]) for r in linhas], [
            ("tarde", "Local fictício B"), ("tarde", "Depósito fictício"),
        ])

    def test_turno_repetido_nao_troca_a_selecao_silenciosamente(self):
        for formato in ((), ("--csv",), ("--resumo",)):
            with self.subTest(formato=formato):
                saida = self.executar("--turno", "manhã", "--turno", "tarde", *formato)
                self.assertEqual(saida.returncode, 2, saida.stderr)
                self.assertEqual(saida.stdout, "")
                self.assertIn("Use --turno uma única vez.", saida.stderr)
        repetido = self.executar("--turno", "manhã", "--turno", "manhã", "--resumo")
        self.assertEqual(repetido.returncode, 2, repetido.stderr)
        self.assertEqual(repetido.stdout, "")

    def test_rejeita_rotulo_que_fica_vazio_apos_normalizacao(self):
        for rotulo in ("\u0301", "\u00a8"):
            with self.subTest(rotulo=rotulo):
                dados = {**DADOS, "entregas": [{"turno": rotulo, "local": "Local fictício"}]}
                for saida in (
                    self.executar("--resumo", dados=dados),
                    self.executar("--resumo", "--turno", rotulo),
                ):
                    self.assertEqual(saida.returncode, 2, saida.stderr)
                    self.assertEqual(saida.stdout, "")
                    self.assertIn("Nome de turno vazio após normalização.", saida.stderr)

    def test_turno_inexistente_falha_sem_escrever_relatorio(self):
        saida = self.executar("--turno", "noite")
        self.assertEqual(saida.returncode, 2, saida.stderr)
        self.assertEqual(saida.stdout, "")
        self.assertIn("Turno não encontrado.", saida.stderr)

    def test_validacao_estrutural_tambem_ocorre_nos_turnos_nao_selecionados(self):
        dados = {**DADOS, "entregas": [
            *DADOS["entregas"], {"turno": "noite", "local": " "},
        ]}
        saida = self.executar("--turno", "tarde", dados=dados)
        self.assertEqual(saida.returncode, 2, saida.stderr)
        self.assertEqual(saida.stdout, "")
        self.assertIn("Use texto não vazio.", saida.stderr)


    def test_rejeita_unicode_incompleto_antes_de_emitir_relatorio(self):
        for caractere in ("\ud800", "\udc00"):
            for campo in ("turno", "local", "base"):
                dados = {**DADOS, "entregas": [dict(DADOS["entregas"][0])]}
                alvo = dados if campo == "base" else dados["entregas"][0]
                alvo[campo] = "Dado fictício " + caractere
                for formato in ((), ("--csv",), ("--resumo-csv",)):
                    with self.subTest(campo=campo, formato=formato, caractere=repr(caractere)):
                        saida = self.executar(*formato, dados=dados)
                        self.assertEqual(saida.returncode, 2, saida.stderr)
                        self.assertEqual(saida.stdout, "")
                        self.assertIn("caractere Unicode incompleto", saida.stderr)
        dados = {**DADOS, "entregas": [{"turno": "Manhã 📦", "local": "Pátio 📦"}]}
        saida = self.executar(dados=dados)
        self.assertEqual(saida.returncode, 0, saida.stderr)
        self.assertEqual(json.loads(saida.stdout)["turnos"]["manha 📦"][0]["entregas"], ["Pátio 📦"])
