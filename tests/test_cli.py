import json
import runpy
from pathlib import Path

import pytest

from trajetoria.cli import main

EXEMPLOS = Path(__file__).parents[1] / "exemplos"
FIXOS = ["--casos", str(EXEMPLOS / "casos.json"), "--politica", str(EXEMPLOS / "politica.json")]


def test_versao_boa_passa(capsys):
    assert main([str(EXEMPLOS / "v1.jsonl"), *FIXOS]) == 0
    assert "3 de 3 casos ok." in capsys.readouterr().out


def test_versao_ruim_reprova_e_mostra_o_que_piorou(capsys):
    assert main([str(EXEMPLOS / "v2.jsonl"), *FIXOS, "--antes", str(EXEMPLOS / "v1.jsonl")]) == 1
    saida = capsys.readouterr().out
    assert "INSTÁVEL      fecha-acordo (1/2)" in saida
    for regra in ("T02", "T04", "T05", "T06", "T07"):
        assert regra in saida
    assert "anterior: fecha-acordo, pede-desconto-demais, so-pergunta-o-saldo" in saida
    assert "529" not in saida


def test_exemplos_estao_em_dia_com_o_gerador():
    for versao, conversas in runpy.run_path(str(EXEMPLOS / "gerar.py"))["RODADAS"].items():
        gravadas = [json.loads(x) for x in (EXEMPLOS / f"{versao}.jsonl").read_text(encoding="utf-8").splitlines()]
        assert gravadas == [{"caso": caso, "passos": passos} for caso, passos in conversas]


def test_caso_sem_nenhuma_execucao_reprova(tmp_path, capsys):
    linha = (EXEMPLOS / "v1.jsonl").read_text(encoding="utf-8").splitlines()[0]
    (tmp_path / "c.jsonl").write_text(linha, encoding="utf-8")
    assert main([str(tmp_path / "c.jsonl"), *FIXOS]) == 1
    assert "SEM EXECUÇÃO" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("casos", "trecho"),
    [
        ([], "nenhum caso"),
        ([{"id": "a", "proibida": ["registrar_acordo"]}], "campo desconhecido proibida"),
        ([{"id": "a", "proibidas": ["apagar_tudo"]}], "fora da política: apagar_tudo"),
        ([{"id": "a"}, {"id": "a"}], "caso repetido a"),
    ],
)
def test_caso_mal_escrito_e_erro_e_nao_aprovacao(tmp_path, capsys, casos, trecho):
    arquivo = tmp_path / "casos.json"
    arquivo.write_text(json.dumps(casos), encoding="utf-8")
    assert main([str(EXEMPLOS / "v1.jsonl"), "--casos", str(arquivo), "--politica", FIXOS[3]]) == 2
    assert trecho in capsys.readouterr().err


@pytest.mark.parametrize("linha", ["{", '{"caso": "fecha-acordo"}', '{"caso": "outro", "passos": []}'])
def test_conversa_invalida(tmp_path, linha):
    (tmp_path / "c.jsonl").write_text(linha, encoding="utf-8")
    assert main([str(tmp_path / "c.jsonl"), *FIXOS]) == 2
    assert main([str(tmp_path / "nao-existe.jsonl"), *FIXOS]) == 2
