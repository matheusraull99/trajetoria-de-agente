"""Junta as execuções por caso e compara com uma rodada anterior."""

from collections import defaultdict
from dataclasses import dataclass, field

from .modelo import ArquivoInvalido, Caso, Conversa, Politica
from .regras import avaliar


@dataclass
class Resultado:
    execucoes: int = 0
    aprovadas: int = 0
    problemas: dict[str, int] = field(default_factory=lambda: defaultdict(int))

    @property
    def estado(self) -> str:
        if self.execucoes == 0:
            return "sem execução"
        if self.aprovadas == self.execucoes:
            return "ok"
        return "instável" if self.aprovadas else "reprovado"


def rodar(conversas: list[Conversa], casos: dict[str, Caso], politica: Politica) -> dict[str, Resultado]:
    resultados = {id_: Resultado() for id_ in casos}
    for conversa in conversas:
        if conversa.caso not in casos:
            raise ArquivoInvalido(f"conversa do caso '{conversa.caso}', que não está nos casos de referência")
        problemas = avaliar(conversa, casos[conversa.caso], politica)
        resultado = resultados[conversa.caso]
        resultado.execucoes += 1
        resultado.aprovadas += not problemas
        # Conta em quantas execuções o problema apareceu, não quantas vezes.
        for texto in {f"{p.regra} {p.mensagem}" for p in problemas}:
            resultado.problemas[texto] += 1
    return resultados


def pioraram(antes: dict[str, Resultado], depois: dict[str, Resultado]) -> list[str]:
    ordem = {"ok": 0, "instável": 1, "reprovado": 2, "sem execução": 3}
    return [id_ for id_ in depois if id_ in antes and ordem[depois[id_].estado] > ordem[antes[id_].estado]]
