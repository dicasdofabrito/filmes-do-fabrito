"""Export diário de ids publicado pelo TMDB."""

from __future__ import annotations

import gzip
import json
from datetime import date, timedelta

import httpx

BASE_EXPORT = "http://files.tmdb.org/p/exports"


def url_export(dia: date) -> str:
    return f"{BASE_EXPORT}/movie_ids_{dia:%m_%d_%Y}.json.gz"


async def baixar_export(
    dia: date, *, client: httpx.AsyncClient | None = None
) -> set[int]:
    """Baixa o export do dia e devolve o conjunto de ids.

    O arquivo é JSONL comprimido: um objeto por linha, não um array.
    """
    proprio = client is None
    cliente = client or httpx.AsyncClient(timeout=httpx.Timeout(120.0))

    try:
        resposta = await cliente.get(url_export(dia))
        resposta.raise_for_status()
        bruto = gzip.decompress(resposta.content)
    finally:
        if proprio:
            await cliente.aclose()

    ids: set[int] = set()
    for linha in bruto.splitlines():
        if linha.strip():
            ids.add(json.loads(linha)["id"])
    return ids


async def baixar_export_mais_recente(
    dia: date, *, client: httpx.AsyncClient | None = None
) -> set[int]:
    """Baixa o export do dia ou, se ele ainda não saiu, o da véspera.

    O TMDB só publica o export do dia por volta das 08:00 UTC. Quando o
    cron do GitHub atrasa e a rodada começa depois da meia-noite UTC, o
    arquivo de "hoje" ainda não existe e o servidor responde 403/404. Nesse
    caso o export de ontem é o mais recente que há, e serve como base.
    """
    try:
        return await baixar_export(dia, client=client)
    except httpx.HTTPStatusError as erro:
        if erro.response.status_code not in (403, 404):
            raise
        return await baixar_export(dia - timedelta(days=1), client=client)


def ids_novos(hoje: set[int], ontem: set[int]) -> set[int]:
    return hoje - ontem
