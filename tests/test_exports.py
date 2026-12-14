import gzip
import json
from datetime import date

import httpx
import respx

import pytest

from sync.exports import (
    baixar_export,
    baixar_export_mais_recente,
    ids_novos,
    url_export,
)


def test_url_export_usa_o_formato_mes_dia_ano():
    assert url_export(date(2026, 8, 27)) == (
        "http://files.tmdb.org/p/exports/movie_ids_08_27_2026.json.gz"
    )


@respx.mock
async def test_baixar_export_le_jsonl_comprimido():
    linhas = b"\n".join(
        json.dumps({"id": i, "original_title": f"F{i}"}).encode() for i in (1, 2, 3)
    )
    respx.get(url_export(date(2026, 8, 27))).mock(
        return_value=httpx.Response(200, content=gzip.compress(linhas))
    )

    assert await baixar_export(date(2026, 8, 27)) == {1, 2, 3}


def test_ids_novos_devolve_apenas_a_diferenca():
    assert ids_novos({1, 2, 3}, {1, 2}) == {3}
    assert ids_novos({1}, {1, 2}) == set()


@respx.mock
async def test_export_mais_recente_cai_para_a_vespera_se_hoje_nao_saiu():
    linhas = b"\n".join(json.dumps({"id": i}).encode() for i in (4, 5))
    respx.get(url_export(date(2026, 12, 14))).mock(return_value=httpx.Response(404))
    respx.get(url_export(date(2026, 12, 13))).mock(
        return_value=httpx.Response(200, content=gzip.compress(linhas))
    )

    assert await baixar_export_mais_recente(date(2026, 12, 14)) == {4, 5}


@respx.mock
async def test_export_mais_recente_nao_engole_outros_erros():
    respx.get(url_export(date(2026, 12, 14))).mock(return_value=httpx.Response(500))

    with pytest.raises(httpx.HTTPStatusError):
        await baixar_export_mais_recente(date(2026, 12, 14))
