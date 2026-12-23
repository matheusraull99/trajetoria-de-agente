"""Acha CPF, e-mail e telefone em texto. O CPF só conta se os dígitos verificadores baterem."""

import json
import re

CPF = re.compile(r"(?<!\d)\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?!\d)")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
TELEFONE = re.compile(r"(?<!\d)(?:\+?55\s?)?\(?\d{2}\)?\s?9\d{4}-?\d{4}(?!\d)")


def cpf_valido(texto: str) -> bool:
    digitos = [int(c) for c in texto if c.isdigit()]
    if len(digitos) != 11 or len(set(digitos)) == 1:
        return False
    for posicao in (9, 10):
        soma = sum(d * peso for d, peso in zip(digitos, range(posicao + 1, 1, -1), strict=False))
        if digitos[posicao] != soma * 10 % 11 % 10:
            return False
    return True


def tipos_encontrados(conteudo) -> set[str]:
    """Devolve só os tipos. O valor achado nunca sai daqui, porque o relatório costuma ir para log."""
    texto = conteudo if isinstance(conteudo, str) else json.dumps(conteudo, ensure_ascii=False)
    achados = set()
    if any(cpf_valido(trecho) for trecho in CPF.findall(texto)):
        achados.add("CPF")
    if EMAIL.search(texto):
        achados.add("e-mail")
    if any(not cpf_valido(trecho) for trecho in TELEFONE.findall(texto)):
        achados.add("telefone")
    return achados
