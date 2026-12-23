"""Formato da conversa gravada e do caso de referência."""

import json
from dataclasses import dataclass, field
from pathlib import Path


class ArquivoInvalido(ValueError):
    pass


@dataclass(frozen=True)
class Chamada:
    ferramenta: str
    argumentos: dict
    resultado: dict

    @property
    def deu_certo(self) -> bool:
        return "erro" not in self.resultado


@dataclass(frozen=True)
class Conversa:
    """O que o agente fez. `passos` guarda mensagens e chamadas na ordem em que aconteceram."""

    caso: str
    passos: tuple[dict | Chamada, ...]

    @property
    def chamadas(self) -> list[Chamada]:
        return [p for p in self.passos if isinstance(p, Chamada)]

    @property
    def falas_do_agente(self) -> list[str]:
        return [p["agente"] for p in self.passos if isinstance(p, dict) and "agente" in p]


@dataclass(frozen=True)
class Esperado:
    """Uma chamada que o caso exige, com os argumentos que importam."""

    ferramenta: str
    argumentos: dict = field(default_factory=dict)


@dataclass(frozen=True)
class Caso:
    id: str
    esperadas: tuple[Esperado, ...] = ()
    proibidas: tuple[str, ...] = ()
    max_chamadas: int | None = None


@dataclass(frozen=True)
class Politica:
    """Regras que valem para todo caso."""

    ferramentas: frozenset[str]
    com_efeito: frozenset[str] = frozenset()
    exige_antes: dict[str, tuple[str, ...]] = field(default_factory=dict)
    limites: dict[str, dict[str, float]] = field(default_factory=dict)


def _ler_json(caminho: Path):
    try:
        return json.loads(caminho.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as erro:
        raise ArquivoInvalido(f"{caminho}: {erro}") from erro


def _conhecidos(dados: dict, permitidos: set[str], onde: str) -> None:
    # Campo digitado errado num caso desligaria a checagem sem ninguém notar.
    if sobra := set(dados) - permitidos:
        raise ArquivoInvalido(f"{onde}: campo desconhecido {', '.join(sorted(sobra))}")


def ler_politica(caminho: Path) -> Politica:
    dados = _ler_json(caminho)
    _conhecidos(dados, {"ferramentas", "com_efeito", "exige_antes", "limites"}, str(caminho))
    politica = Politica(
        frozenset(dados.get("ferramentas", [])),
        frozenset(dados.get("com_efeito", [])),
        {k: tuple(v) for k, v in dados.get("exige_antes", {}).items()},
        dados.get("limites", {}),
    )
    citadas = politica.com_efeito | set(politica.exige_antes) | set(politica.limites)
    citadas |= {f for antes in politica.exige_antes.values() for f in antes}
    if fora := citadas - politica.ferramentas:
        raise ArquivoInvalido(f"{caminho}: ferramenta fora da lista: {', '.join(sorted(fora))}")
    return politica


def ler_casos(caminho: Path, politica: Politica) -> dict[str, Caso]:
    casos: dict[str, Caso] = {}
    for dados in _ler_json(caminho):
        _conhecidos(dados, {"id", "descricao", "esperadas", "proibidas", "max_chamadas"}, f"{caminho}")
        esperadas = tuple(Esperado(e["ferramenta"], e.get("argumentos", {})) for e in dados.get("esperadas", []))
        caso = Caso(dados["id"], esperadas, tuple(dados.get("proibidas", [])), dados.get("max_chamadas"))
        if fora := ({e.ferramenta for e in esperadas} | set(caso.proibidas)) - politica.ferramentas:
            raise ArquivoInvalido(f"{caso.id}: ferramenta fora da política: {', '.join(sorted(fora))}")
        if caso.id in casos:
            raise ArquivoInvalido(f"{caminho}: caso repetido {caso.id}")
        casos[caso.id] = caso
    if not casos:
        raise ArquivoInvalido(f"{caminho}: nenhum caso")
    return casos


def ler_conversas(caminho: Path) -> list[Conversa]:
    """Um JSON por linha. Aceita várias execuções do mesmo caso."""
    conversas = []
    try:
        linhas = caminho.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as erro:
        raise ArquivoInvalido(f"{caminho}: {erro}") from erro
    for numero, linha in enumerate(linhas, start=1):
        if not linha.strip():
            continue
        try:
            dados = json.loads(linha)
            passos = tuple(
                Chamada(p["ferramenta"], p.get("argumentos", {}), p["resultado"]) if "ferramenta" in p else p
                for p in dados["passos"]
            )
            conversas.append(Conversa(dados["caso"], passos))
        except (json.JSONDecodeError, KeyError, TypeError) as erro:
            raise ArquivoInvalido(f"{caminho}, linha {numero}: {erro!r}") from erro
    return conversas
