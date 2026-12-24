"""Testa a distribuição em uma pasta limpa usando apenas dados fictícios."""
import csv
import hashlib
import io
import json
from pathlib import Path
import statistics
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from urllib.parse import parse_qs, urlsplit
from zipfile import ZipFile
from pacote import build, PREFIX, FILES


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


with TemporaryDirectory() as folder:
    root = Path(folder)
    a, b = root / "a.zip", root / "b.zip"
    digest = build(a)
    assert digest == build(b) and a.read_bytes() == b.read_bytes()
    with ZipFile(a) as archive:
        assert archive.testzip() is None
        assert archive.namelist() == [f"{PREFIX}/{name}" for name in FILES]
        archive.extractall(root)
    print(f"ZIP {a.stat().st_size} bytes SHA256 {digest}", flush=True)
    extracted = root / PREFIX
    scenario = {"base": "Base Fictícia", "retornar_base": True,
                "entregas": [{"turno": "Manhã", "local": f"Destino Fictício {i}"} for i in range(5)]}
    entry = extracted / "cenario.json"
    entry.write_text(json.dumps(scenario), encoding="utf-8")
    before = sha(entry)
    cmd = [sys.executable, "app.py"]
    def cli(*flags):
        return subprocess.check_output(cmd + [entry.name, *flags], cwd=extracted)
    assert subprocess.check_output(cmd + ["--version"], cwd=extracted).strip() == b"1.0.0"
    assert cli("--validar") == b""
    summary = json.loads(cli("--resumo"))
    assert summary == {"total_turnos": 1, "total_entregas": 5, "total_trechos": 3, "total_retornos": 1}
    assert b"Fict" not in cli("--resumo-csv")
    result = json.loads(cli())
    legs = result["turnos"]["manha"]
    assert [len(item["entregas"]) for item in legs] == [4, 1, 0]
    for leg in legs:
        url = urlsplit(leg["google_maps"])
        assert url.scheme == "https" and url.netloc == "www.google.com"
        query = parse_qs(url.query)
        assert query["origin"] == [leg["origem"]] and len(leg["google_maps"]) <= 2048
        assert query["destination"] == [leg.get("destino") or leg["entregas"][-1]]
    assert len(list(csv.reader(io.StringIO(cli("--csv").decode()), delimiter=";"))) == 7
    assert json.loads(cli("--sem-retorno", "--resumo"))["total_retornos"] == 0
    assert sha(entry) == before
    print(f"SHA256 cenário intacto: {before}")
    subprocess.run([sys.executable, "-m", "unittest", "discover", "-q"], cwd=extracted, check=True)
    for n in (10, 100, 500):
        data = json.dumps({"base":"Base fictícia","entregas":[{"turno":"T","local":f"Destino {i}"} for i in range(n)]}).encode()
        times = []
        for _ in range(5):
            start = perf_counter()
            output = subprocess.check_output(cmd + ["-", "--resumo"], cwd=extracted, input=data)
            times.append((perf_counter() - start) * 1000)
            assert json.loads(output)["total_entregas"] == n
        print(f"{n} entregas: mediana {statistics.median(times):.2f} ms (5 processos)")
