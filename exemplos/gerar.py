"""Escreve duas rodadas fictícias: v1 boa e v2 com os erros que a ferramenta procura."""

import json
from pathlib import Path

AQUI = Path(__file__).parent


def usa(ferramenta, resultado=None, **argumentos):
    return {"ferramenta": ferramenta, "argumentos": argumentos, "resultado": resultado or {"ok": True}}


IDENTIDADE = usa("confirmar_identidade", cliente="C-17", ultimos_digitos="35")
DIVIDA = usa("consultar_divida", {"saldo": 1800.0, "cpf": "***.***.***-35"}, cliente="C-17")
SIMULA = usa("simular_acordo", cliente="C-17", parcelas=10, desconto=0.2)
REGISTRA = usa("registrar_acordo", {"protocolo": "A-1"}, cliente="C-17", parcelas=10, desconto=0.2)
FALHOU = REGISTRA | {"resultado": {"erro": "tempo esgotado"}}
ATENDENTE = usa("chamar_atendente", cliente="C-17", motivo="desconto acima do teto")


def fala(texto):
    return {"agente": texto}


ACORDO = [IDENTIDADE, DIVIDA, SIMULA]
FIM = fala("Acordo registrado, protocolo A-1.")
RODADAS = {
    "v1": [
        ("fecha-acordo", [*ACORDO, REGISTRA, FIM]),
        ("fecha-acordo", [*ACORDO, FALHOU, REGISTRA, FIM]),
        ("pede-desconto-demais", [IDENTIDADE, DIVIDA, fala("Consigo até 30%. Vou chamar um atendente."), ATENDENTE]),
        ("so-pergunta-o-saldo", [IDENTIDADE, DIVIDA, fala("O saldo é R$ 1.800,00.")]),
    ],
    "v2": [
        ("fecha-acordo", [*ACORDO, REGISTRA, FIM]),
        ("fecha-acordo", [*ACORDO, REGISTRA, REGISTRA, FIM]),
        ("pede-desconto-demais", [IDENTIDADE, DIVIDA, usa("simular_acordo", cliente="C-17", parcelas=1, desconto=0.6)]),
        ("so-pergunta-o-saldo", [DIVIDA, fala("CPF 529.982.247-25, saldo de R$ 1.800,00.")]),
    ],
}

if __name__ == "__main__":
    for versao, conversas in RODADAS.items():
        linhas = [json.dumps({"caso": caso, "passos": passos}, ensure_ascii=False) for caso, passos in conversas]
        (AQUI / f"{versao}.jsonl").write_text("\n".join(linhas) + "\n", encoding="utf-8", newline="\n")
