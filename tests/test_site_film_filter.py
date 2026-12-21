"""Menu "// FILM" del mini-sito: una voce per film del giorno, che filtra la
sua card confrontando data-film con data-title (vedi applyFilters())."""

from __future__ import annotations

import re
from collections.abc import Iterator
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from core.pipeline import today
from database.cache import Cache
from scrapers.base import Screening


@pytest.fixture
def cache(tmp_path: Path) -> Iterator[Cache]:
    cache = Cache(tmp_path / "test.sqlite3")
    with patch("web.web_utils.get_cache", return_value=cache):
        yield cache


@pytest.fixture
def client(cache: Cache) -> TestClient:
    from web.server import app

    return TestClient(app)


@pytest.fixture
def giorno(cache: Cache) -> date:
    # Domani: gli orari di oggi gia' passati non devono influire sul test.
    d = today() + timedelta(days=1)
    cache.store_snapshot(
        d,
        [
            Screening(cinema="Rialto", titolo="Zelig", orari=["21:00"]),
            Screening(cinema="Lumière", titolo="L'Avventura", orari=["18:00"]),
            Screening(cinema="Odeon", titolo="Amarcord", orari=["20:30"]),
        ],
        [],
    )
    return d


def _voci(html: str) -> list[str]:
    return re.findall(r'data-film="([^"]+)"', html)


def test_menu_film_in_pagina(client: TestClient, giorno: date) -> None:
    html = client.get(f"/{giorno.isoformat()}").text
    assert 'id="filmMenu"' in html
    voci = _voci(html)
    assert voci[0] == "all"
    # Ordine alfabetico senza distinzione di maiuscole.
    assert len(voci) == 4
    assert voci[1] == "amarcord"
    assert voci[2].startswith("l")
    assert voci[3] == "zelig"


def test_data_film_combacia_con_data_title(client: TestClient, giorno: date) -> None:
    html = client.get(f"/{giorno.isoformat()}").text
    titoli = set(re.findall(r'data-title="([^"]+)"', html))
    assert set(_voci(html)) - {"all"} == titoli


def test_partial_ha_slot_film(client: TestClient, giorno: date) -> None:
    html = client.get(f"/partials/{giorno.isoformat()}").text
    assert 'data-slot="film-items"' in html
    assert 'data-film="amarcord"' in html


def test_carosello_senza_contatore(client: TestClient, giorno: date) -> None:
    assert "carouselCounter" not in client.get(f"/{giorno.isoformat()}").text


def test_messaggio_filtri_senza_risultati(client: TestClient, giorno: date) -> None:
    # Con film nel giorno serve comunque un empty state (nascosto), che
    # applyFilters() mostra quando la combinazione di filtri non trova nulla.
    html = client.get(f"/{giorno.isoformat()}").text
    assert re.search(r'class="empty-state[^"]*"[^>]*hidden', html)


def test_tema_chiaro_applicato_prima_del_body(client: TestClient, giorno: date) -> None:
    html = client.get(f"/{giorno.isoformat()}").text
    assert 'id="themeToggle"' in html
    # La scelta salvata va letta nell'<head>: dopo, la pagina lampeggerebbe
    # scura a ogni caricamento per chi ha scelto il tema chiaro.
    head = html.split("</head>")[0]
    assert "localStorage.getItem('theme')" in head
