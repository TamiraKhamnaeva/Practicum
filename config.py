"""Конфигурация бота: загружает переменные окружения из файла .env."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

BOT_TOKEN: str | None = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise RuntimeError(
        "BOT_TOKEN не найден. Создайте файл .env рядом с bot.py и добавьте "
        "строку BOT_TOKEN=<токен_от_BotFather>."
    )

PROXY_URL: str | None = os.getenv("PROXY_URL") or None

DB_PATH: Path = BASE_DIR / "bot.db"
