import argparse
import sys
from pathlib import Path

from .modelo import ArquivoInvalido, ler_casos, ler_conversas, ler_politica
from .relatorio import pioraram, rodar


def main(argumentos: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ler = argparse.ArgumentParser(prog="trajetoria-de-agente", description="Avalia o caminho do agente, caso a caso.")
    ler.add_argument("conversas", type=Path, help="conversas gravadas, um JSON por linha")
    ler.add_argument("--casos", type=Path, required=True)
    ler.add_argument("--politica", type=Path, required=True)
    ler.add_argument("--antes", type=Path, help="conversas da versão anterior; mostra o que piorou")
    opcoes = ler.parse_args(argumentos)

    try:
        politica = ler_politica(opcoes.politica)
        casos = ler_casos(opcoes.casos, politica)
        resultados = rodar(ler_conversas(opcoes.conversas), casos, politica)
        antes = rodar(ler_conversas(opcoes.antes), casos, politica) if opcoes.antes else {}
    except ArquivoInvalido as erro:
        print(f"erro: {erro}", file=sys.stderr)
        return 2

    for id_, r in resultados.items():
        print(f"{r.estado.upper():<13} {id_} ({r.aprovadas}/{r.execucoes})")
        for texto, vezes in r.problemas.items():
            print(f"              {texto} [{vezes} de {r.execucoes}]")
    if opcoes.antes:
        lista = pioraram(antes, resultados)
        print(f"\nPiorou em relação à versão anterior: {', '.join(lista) or 'nenhum caso'}")

    bons = sum(r.estado == "ok" for r in resultados.values())
    print(f"\n{bons} de {len(resultados)} casos ok.")
    return 0 if bons == len(resultados) else 1


if __name__ == "__main__":
    sys.exit(main())
