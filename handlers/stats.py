"""Раздел «📈 Статистика».

По каждой привычке выводим:
  • всего выполнений
  • текущая серия дней подряд (streak)
  • процент выполнения за последние 7 дней с прогресс-баром
"""

from __future__ import annotations

from aiogram import F, Router
from aiogram.types import Message

from database import HabitStats, get_or_create_user, get_stats, list_habits
from keyboards import BTN_STATS

router = Router(name="stats")

WEEK_DAYS = 7
BAR_SLOTS = 7


@router.message(F.text == BTN_STATS)
async def show_stats(message: Message) -> None:
    if message.from_user is None:
        return

    user_id = await get_or_create_user(message.from_user.id)
    habits = await list_habits(user_id)

    if not habits:
        await message.answer(
            "Пока нечего считать — у тебя нет привычек.\n\n"
            "Добавь первую через «➕ Добавить привычку»."
        )
        return

    lines: list[str] = ["📈 <b>Твоя статистика</b>\n"]
    for habit in habits:
        stats = await get_stats(habit.id)
        if stats is None:
            continue
        lines.append(_format_habit_block(stats))

    await message.answer("\n".join(lines))


def _format_habit_block(stats: HabitStats) -> str:
    percent = round(stats.week_done_days / WEEK_DAYS * 100)
    bar = _progress_bar(stats.week_done_days, BAR_SLOTS)
    streak_label = (
        f"🔥 Серия: <b>{stats.streak}</b> {_plural_days(stats.streak)}"
        if stats.streak > 0
        else "💤 Серия: пока нет — начни сегодня"
    )

    return (
        f"\n🌱 <b>{_escape(stats.name)}</b>\n"
        f"  • Всего: <b>{stats.total}</b> {_plural_times(stats.total)}\n"
        f"  • {streak_label}\n"
        f"  • За 7 дней: <code>{bar}</code>  "
        f"<b>{stats.week_done_days}/{WEEK_DAYS}</b> ({percent}%)"
    )


def _progress_bar(done: int, total: int) -> str:
    done = max(0, min(done, total))
    return "▓" * done + "░" * (total - done)


def _plural_days(n: int) -> str:
    return _plural_ru(n, "день", "дня", "дней")


def _plural_times(n: int) -> str:
    return _plural_ru(n, "раз", "раза", "раз")


def _plural_ru(n: int, one: str, few: str, many: str) -> str:
    n_abs = abs(n) % 100
    n1 = n_abs % 10
    if 10 < n_abs < 20:
        return many
    if 1 < n1 < 5:
        return few
    if n1 == 1:
        return one
    return many


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
