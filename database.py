"""Слой работы с базой данных (SQLite через aiosqlite).

В файле bot.db три таблицы:
    users       — пользователи Telegram
    habits      — привычки пользователя
    habit_logs  — отметки «выполнено» по датам

Защита от повторной отметки одной привычки в один день реализована
UNIQUE-индексом по паре (habit_id, log_date). Повторная вставка приводит
к sqlite3.IntegrityError, который мы ловим в обработчиках.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

import aiosqlite

from config import DB_PATH


@dataclass(slots=True)
class Habit:
    id: int
    name: str


@dataclass(slots=True)
class HabitStats:
    habit_id: int
    name: str
    total: int
    streak: int
    week_done_days: int


_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    telegram_id  INTEGER NOT NULL UNIQUE,
    created_at   TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS habits (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name        TEXT    NOT NULL,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_habits_user ON habits(user_id);

CREATE TABLE IF NOT EXISTS habit_logs (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    habit_id   INTEGER NOT NULL REFERENCES habits(id) ON DELETE CASCADE,
    log_date   TEXT    NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_habit_log_unique
    ON habit_logs(habit_id, log_date);
"""


async def init_db() -> None:
    """Создаёт файл bot.db и все таблицы, если их ещё нет."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("PRAGMA foreign_keys = ON")
        await db.executescript(_SCHEMA)
        await db.commit()


async def get_or_create_user(telegram_id: int) -> int:
    """Возвращает внутренний user_id, создавая запись при первом обращении."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO users(telegram_id) VALUES (?)",
            (telegram_id,),
        )
        await db.commit()
        async with db.execute(
            "SELECT id FROM users WHERE telegram_id = ?",
            (telegram_id,),
        ) as cur:
            row = await cur.fetchone()
            assert row is not None
            return int(row[0])


async def add_habit(user_id: int, name: str) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "INSERT INTO habits(user_id, name) VALUES (?, ?)",
            (user_id, name),
        )
        await db.commit()
        return int(cur.lastrowid or 0)


async def list_habits(user_id: int) -> list[Habit]:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT id, name FROM habits WHERE user_id = ? ORDER BY created_at",
            (user_id,),
        ) as cur:
            rows = await cur.fetchall()
    return [Habit(id=int(r[0]), name=str(r[1])) for r in rows]


async def get_habit(habit_id: int, user_id: int) -> Habit | None:
    """Возвращает привычку, только если она принадлежит этому пользователю."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT id, name FROM habits WHERE id = ? AND user_id = ?",
            (habit_id, user_id),
        ) as cur:
            row = await cur.fetchone()
    if row is None:
        return None
    return Habit(id=int(row[0]), name=str(row[1]))


async def mark_done(habit_id: int, on_date: date) -> bool:
    """Пытается записать отметку «выполнено» за указанный день.

    Возвращает True, если запись создана, и False, если на эту дату
    уже есть отметка (сработал UNIQUE-индекс).
    """
    try:
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "INSERT INTO habit_logs(habit_id, log_date) VALUES (?, ?)",
                (habit_id, on_date.isoformat()),
            )
            await db.commit()
        return True
    except aiosqlite.IntegrityError:
        return False


async def get_stats(habit_id: int) -> HabitStats | None:
    """Считает статистику по одной привычке: всего, streak, дни за 7 суток."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT id, name FROM habits WHERE id = ?",
            (habit_id,),
        ) as cur:
            habit_row = await cur.fetchone()
        if habit_row is None:
            return None

        async with db.execute(
            "SELECT COUNT(*) FROM habit_logs WHERE habit_id = ?",
            (habit_id,),
        ) as cur:
            total = int((await cur.fetchone())[0])

        async with db.execute(
            "SELECT log_date FROM habit_logs WHERE habit_id = ? ORDER BY log_date DESC",
            (habit_id,),
        ) as cur:
            dates_rows = await cur.fetchall()

    log_dates: set[date] = {date.fromisoformat(r[0]) for r in dates_rows}

    today = date.today()
    streak = _calc_streak(log_dates, today)

    week_window = {today - timedelta(days=i) for i in range(7)}
    week_done_days = len(log_dates & week_window)

    return HabitStats(
        habit_id=int(habit_row[0]),
        name=str(habit_row[1]),
        total=total,
        streak=streak,
        week_done_days=week_done_days,
    )


def _calc_streak(log_dates: set[date], today: date) -> int:
    """Возвращает длину серии дней подряд, заканчивающейся сегодня или вчера.

    Если сегодня ещё не отмечено, серия считается от вчерашнего дня,
    чтобы пользователь не «терял» streak до конца дня.
    """
    if today in log_dates:
        current = today
    elif (today - timedelta(days=1)) in log_dates:
        current = today - timedelta(days=1)
    else:
        return 0

    streak = 0
    while current in log_dates:
        streak += 1
        current -= timedelta(days=1)
    return streak
