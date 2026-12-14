from __future__ import annotations

from datetime import datetime
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from bot.telegram_bot import CinemaBot
from config import settings
from core import today
from database.cache import Cache
from scrapers.base import Screening

pytestmark = pytest.mark.asyncio


@pytest.fixture
def bot(tmp_path: Path) -> CinemaBot:
    cache = Cache(tmp_path / "cache.sqlite3")
    cache.store_snapshot(
        today(), [Screening(cinema="Rialto", titolo="Film", orari=["21:00"])], []
    )
    b = CinemaBot.__new__(CinemaBot)
    b._start_web = False
    b._cache = cache
    b._app = MagicMock()
    b._app.bot.send_message = AsyncMock()
    b._scheduler = MagicMock()
    return b


def _at(hour: int, minute: int) -> datetime:
    return datetime.combine(today(), datetime.min.time()).replace(
        hour=hour, minute=minute
    )


async def test_job_broadcast_non_ripete_se_gia_inviato(bot: CinemaBot) -> None:
    await bot._job_broadcast()
    sent = bot._app.bot.send_message.await_count
    assert sent > 0

    await bot._job_broadcast()
    assert bot._app.bot.send_message.await_count == sent


async def test_avvio_prima_dell_orario_non_invia(bot: CinemaBot) -> None:
    before = _at(settings.broadcast_cron_hour, settings.broadcast_cron_minute)
    before = before.replace(hour=max(0, before.hour - 1), minute=0)
    with patch("bot.telegram_bot.now", return_value=before):
        await bot._post_init(bot._app)
    bot._app.bot.send_message.assert_not_awaited()
    assert not bot._cache.is_broadcast_done_today(today())


async def test_avvio_dopo_l_orario_recupera_il_broadcast(bot: CinemaBot) -> None:
    with patch("bot.telegram_bot.now", return_value=_at(23, 59)):
        await bot._post_init(bot._app)
    bot._app.bot.send_message.assert_awaited()
    assert bot._cache.is_broadcast_done_today(today())
