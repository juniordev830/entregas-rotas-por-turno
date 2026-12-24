"""Cria ZIP fonte reproduzível com manifesto explícito, sem dados do operador."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_STORED
import sys
import hashlib

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "entregas-rotas-por-turno-1.0.0"
FILES = (
    'CHANGELOG.md',
    'LICENSE',
    'README.md',
    'app.py',
    'docs/ENGENHARIA_REVERSA.md',
    'docs/PRIVACIDADE_LOCALIZACAO.md',
    'docs/specs/turno-inequivoco.md',
    'exemplo.json',
    'relatorio_csv.py',
    'test_app.py',
    'test_limite_trecho_cli.py',
    'test_privacidade.py',
    'test_regressoes.py',
    'test_resumo_cli.py',
    'test_saida_csv.py',
    'test_sem_retorno_cli.py',
    'test_stdin.py',
    'test_turno_cli.py',
    'test_validar_cli.py',
    'test_waypoints_safety.py',
    'tools/pacote.py',
    'tools/verificar.py',
)

def build(destination):
    with ZipFile(destination, "x", compression=ZIP_STORED) as archive:
        for name in FILES:
            source = ROOT / name
            if source.is_symlink() or not source.is_file():
                raise ValueError(f"Fonte de distribuição inválida: {name}")
            entry = ZipInfo(f"{PREFIX}/{name}", (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, source.read_bytes())
    return hashlib.sha256(Path(destination).read_bytes()).hexdigest()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Uso: python tools/pacote.py NOVO_ARQUIVO.zip")
    print(build(sys.argv[1]))
