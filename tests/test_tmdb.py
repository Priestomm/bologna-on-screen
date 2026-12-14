from __future__ import annotations

import logging
import time
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
import requests

from scrapers.tmdb import TmdbClient

_KEY = "chiave-segreta-123"


@pytest.fixture
def session() -> MagicMock:
    return MagicMock()


@pytest.fixture
def client(tmp_path: Path, session: MagicMock) -> TmdbClient:
    c = TmdbClient()
    c._api_key = _KEY
    c._cache_path = tmp_path / "tmdb.sqlite3"
    c._init_schema()
    c._session = session
    return c


def _response(payload: dict) -> MagicMock:
    resp = MagicMock()
    resp.json.return_value = payload
    return resp


def test_non_trovato_resta_in_cache(client: TmdbClient, session: MagicMock) -> None:
    session.get.return_value = _response({"results": []})

    assert client._get_movie_info("Film Inesistente Xyz", "") == ("", "", "", "", "", 0)
    calls = session.get.call_count
    assert calls > 0

    assert client._get_movie_info("Film Inesistente Xyz", "") == ("", "", "", "", "", 0)
    assert session.get.call_count == calls


def test_non_trovato_scade_dopo_un_giorno(
    client: TmdbClient, session: MagicMock
) -> None:
    session.get.return_value = _response({"results": []})
    client._get_movie_info("Film Inesistente Xyz", "")
    calls = session.get.call_count

    with patch("scrapers.tmdb.time.time", return_value=time.time() + 2 * 86400):
        client._get_movie_info("Film Inesistente Xyz", "")
    assert session.get.call_count > calls


def test_errore_non_logga_la_api_key(
    client: TmdbClient, session: MagicMock, caplog: pytest.LogCaptureFixture
) -> None:
    session.get.side_effect = requests.HTTPError(
        f"401 for url: https://api.themoviedb.org/3/search/movie?api_key={_KEY}&query=x"
    )
    tmdb_logger = logging.getLogger("scrapers.tmdb")
    tmdb_logger.addHandler(caplog.handler)
    try:
        assert client._search("x") == []
    finally:
        tmdb_logger.removeHandler(caplog.handler)

    assert "TMDb search fallito" in caplog.text
    assert _KEY not in caplog.text
