'Agrupe destinos por turno e gere links com até quatro entregas em cada trecho.'


from unicodedata import combining, normalize


def texto(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Use texto não vazio.")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError("O texto contém caractere Unicode incompleto.") from None
    if any((ord(c) < 32 and c not in "\t\r\n") or 127 <= ord(c) <= 159 for c in value):
        raise ValueError("O texto contém caracteres de controle inválidos.")
    return value.strip()


def chave(value):
    # Converter grafias tipográficas antes de comparar maiúsculas e minúsculas.
    rotulo = normalize("NFKD", texto(value))
    normalizado = "".join(
        c for c in normalize("NFKD", rotulo.casefold()) if not combining(c)
    ).strip()
    if not normalizado:
        raise ValueError("Nome de turno vazio após normalização.")
    return normalizado


from urllib.parse import urlencode


MODOS = {"carro": "driving", "a-pe": "walking", "bicicleta": "bicycling", "onibus": "transit"}


class EnderecoExcedeLimite(ValueError):
    pass


def _url(acao, parametros):
    url = "https://www.google.com/maps/" + acao + "?" + urlencode({"api": 1, **parametros})
    if len(url) > 2048:
        raise EnderecoExcedeLimite("O endereço gerado ultrapassa o limite do Google Maps.")
    return url


def rota(origem, destino, modo="carro", paradas=(), evitar_pedagios=False):
    if isinstance(paradas, (str, bytes)) or paradas is None:
        raise ValueError("As paradas devem ser uma sequência de endereços.")
    try:
        from itertools import islice
        pontos = [texto(parada) for parada in islice(paradas, 4)]
    except TypeError as exc:
        raise ValueError("As paradas devem ser uma sequência de endereços.") from exc
    if len(pontos) > 3 or any("|" in parada for parada in pontos):
        raise ValueError("Use até 3 paradas por link e evite o caractere |.")
    if modo not in MODOS:
        raise ValueError(f"Modo desconhecido: {modo}")
    params = {"origin": texto(origem), "destination": texto(destino), "travelmode": MODOS[modo]}
    if pontos:
        params["waypoints"] = "|".join(pontos)
    if evitar_pedagios:
        params["avoid"] = "tolls"
    return _url("dir/", params)


MAX_ENTREGAS_POR_TRECHO = 4


def run(data, *, turno_selecionado=None, entregas_por_trecho=MAX_ENTREGAS_POR_TRECHO,
        incluir_retorno=True, forcar_retorno=False):
    if type(entregas_por_trecho) is not int or not 1 <= entregas_por_trecho <= MAX_ENTREGAS_POR_TRECHO:
        raise ValueError("Informe de 1 a 4 entregas por trecho.")
    if not isinstance(data, dict):
        raise ValueError("A entrada deve ser um objeto JSON.")
    entregas = data.get("entregas")
    if not isinstance(entregas, list) or len(entregas) > 500 or any(
        not isinstance(item, dict) for item in entregas
    ):
        raise ValueError("Informe até 500 entregas como objetos.")
    base = texto(data["base"])
    retornar = data.get("retornar_base", False)
    if type(retornar) is not bool:
        raise ValueError("retornar_base deve ser verdadeiro ou falso.")
    turnos = {}
    for item in entregas:
        turno = chave(item["turno"])
        turnos.setdefault(turno, []).append(texto(item["local"]))
    if turno_selecionado is not None:
        selecionado = chave(turno_selecionado)
        if selecionado not in turnos:
            raise ValueError("Turno não encontrado.")
        turnos = {selecionado: turnos[selecionado]}
    rotas = {}
    for turno, locais in turnos.items():
        origem = base
        trechos = []
        inicio = 0
        while inicio < len(locais):
            tamanho = min(entregas_por_trecho, len(locais) - inicio)
            # Maps uses a literal pipe to separate intermediate waypoints.
            # Such an address can still be the endpoint of this segment.
            for offset, local in enumerate(locais[inicio:inicio + tamanho]):
                if "|" in local:
                    tamanho = offset + 1
                    break
            while True:
                paradas = locais[inicio:inicio + tamanho]
                destino = paradas[-1]
                try:
                    link = rota(origem, destino, paradas=paradas[:-1])
                except EnderecoExcedeLimite:
                    if tamanho == 1:
                        raise
                    tamanho -= 1
                else:
                    break
            trechos.append({"origem": origem, "entregas": paradas, "google_maps": link})
            inicio += tamanho
            origem = destino
        if incluir_retorno and (retornar or forcar_retorno) and origem != base:
            trechos.append({"origem": origem, "entregas": [],
                            "google_maps": rota(origem, base), "retorno_base": True, "destino": base})
        rotas[turno] = trechos
    return {"turnos": rotas, "total_trechos": sum(len(v) for v in rotas.values())}


import argparse
import os
import stat
import sys
from relatorio_csv import escrever_csv, escrever_resumo_csv
import json
from pathlib import Path

MAX_JSON_BYTES = 1_000_000


def objeto_sem_campos_repetidos(pares):
    objeto = {}
    for chave, valor in pares:
        if chave in objeto:
            raise ValueError("Campo JSON repetido.")
        objeto[chave] = valor
    return objeto


def rejeitar_constante_json(constante):
    raise ValueError(f"Constante numérica inválida em JSON: {constante}.")


def ler_entrada(caminho):
    """Lê até o limite, rejeitando links finais e arquivos especiais."""
    if caminho == "-":
        return sys.stdin.buffer.read(MAX_JSON_BYTES + 1)
    path = Path(caminho)
    anterior = path.lstat()
    if not stat.S_ISREG(anterior.st_mode):
        raise ValueError("A entrada deve ser um arquivo regular ou stdin.")
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    fd = os.open(path, flags)
    try:
        atual = os.fstat(fd)
        if not stat.S_ISREG(atual.st_mode) or not os.path.samestat(anterior, atual):
            raise ValueError("A entrada mudou durante a abertura.")
        with os.fdopen(fd, "rb", closefd=False) as source:
            return source.read(MAX_JSON_BYTES + 1)
    finally:
        os.close(fd)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version="1.0.0")
    parser.add_argument("entrada", help="Arquivo JSON com os dados ou - para a entrada padrão")
    parser.add_argument("--turno", action="append", help="Gerar o relatório só para o turno indicado (uma vez)")
    parser.add_argument(
        "--entregas-por-trecho", type=int, choices=range(1, MAX_ENTREGAS_POR_TRECHO + 1),
        default=MAX_ENTREGAS_POR_TRECHO, metavar="N",
        help="Limitar as entregas por trecho de 1 a 4 (padrão: 4)",
    )
    retorno = parser.add_mutually_exclusive_group()
    retorno.add_argument("--sem-retorno", action="store_true",
                        help="Não gerar trechos de retorno, mesmo quando previstos no JSON")
    retorno.add_argument("--com-retorno", action="store_true",
                         help="Simular o retorno à base mesmo quando não previsto no JSON")
    formato = parser.add_mutually_exclusive_group()
    formato.add_argument("--csv", action="store_true", help="Exportar o itinerário das entregas por turno em CSV")
    formato.add_argument("--resumo", action="store_true", help="Exportar apenas as contagens, sem endereços ou links")
    formato.add_argument("--resumo-csv", action="store_true", help="Exportar apenas as contagens em CSV, sem endereços ou links")
    formato.add_argument("--validar", action="store_true",
                        help="Verificar a entrada e o roteiro selecionado sem publicar o relatório")
    args = parser.parse_args()
    if args.turno and len(args.turno) > 1:
        parser.error("Use --turno uma única vez.")
    turno_selecionado = args.turno[0] if args.turno else None

    try:
        raw = ler_entrada(args.entrada)
        if len(raw) > MAX_JSON_BYTES:
            raise ValueError("JSON excede o limite de 1 MB.")
        data = json.loads(
            raw.decode("utf-8-sig"),
            object_pairs_hook=objeto_sem_campos_repetidos,
            parse_constant=rejeitar_constante_json,
        )
        if not isinstance(data, dict):
            raise ValueError("A entrada deve ser um objeto JSON.")
        result = run(data, turno_selecionado=turno_selecionado,
                     entregas_por_trecho=args.entregas_por_trecho,
                     incluir_retorno=not args.sem_retorno, forcar_retorno=args.com_retorno)
        if args.resumo or args.resumo_csv:
            total_entregas = total_retornos = 0
            for trechos in result["turnos"].values():
                for trecho in trechos:
                    total_entregas += len(trecho["entregas"])
                    total_retornos += int(trecho.get("retorno_base", False))
            result = {
                "total_turnos": len(result["turnos"]),
                "total_entregas": total_entregas,
                "total_trechos": result["total_trechos"],
                "total_retornos": total_retornos,
            }
    except RecursionError:
        parser.exit(2, "O JSON tem níveis de aninhamento demais.\n")
    except OSError:
        parser.exit(2, "Não foi possível ler a entrada.\n")
    except UnicodeError:
        parser.exit(2, "A entrada deve usar UTF-8 válido.\n")
    except (KeyError, TypeError):
        parser.exit(2, "Erro nos dados: campos obrigatórios ausentes ou formato inválido.\n")
    except ValueError as exc:
        parser.exit(2, f"Erro nos dados ou na execução: {exc}\n")

    if args.validar:
        return

    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    if args.csv:
        escrever_csv(result, sys.stdout)
    elif args.resumo_csv:
        escrever_resumo_csv(result, sys.stdout)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
