"""Список привычек, экран одной привычки и отметка «Выполнено за сегодня».

Защита от повторной отметки: на уровне БД стоит UNIQUE-индекс на пару
(habit_id, log_date). Если запись уже есть, mark_done вернёт False —
показываем пользователю дружелюбное сообщение.
"""

from __future__ import annotations

from datetime import date

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from database import (
    Habit,
    get_habit,
    get_or_create_user,
    list_habits,
    mark_done,
)
from keyboards import (
    BTN_LIST,
    CB_HABIT_BACK,
    CB_HABIT_DONE,
    CB_HABIT_OPEN,
    habit_actions_kb,
    habits_list_kb,
)

router = Router(name="habits")

LIST_TITLE = "📋 <b>Твои привычки</b>\n\nВыбери привычку, чтобы отметить её или посмотреть детали."
EMPTY_TEXT = (
    "У тебя пока нет привычек.\n\n"
    "Нажми «➕ Добавить привычку» в меню, чтобы создать первую."
)


@router.message(F.text == BTN_LIST)
async def show_habits(message: Message) -> None:
    if message.from_user is None:
        return
    user_id = await get_or_create_user(message.from_user.id)
    habits = await list_habits(user_id)

    if not habits:
        await message.answer(EMPTY_TEXT)
        return

    await message.answer(LIST_TITLE, reply_markup=habits_list_kb(habits))


@router.callback_query(F.data.startswith(f"{CB_HABIT_OPEN}:"))
async def open_habit(callback: CallbackQuery) -> None:
    habit = await _resolve_habit_from_callback(callback)
    if habit is None:
        return

    text = (
        f"🌱 <b>{_escape(habit.name)}</b>\n\n"
        "Готов(а) засчитать выполнение за сегодня?"
    )
    if isinstance(callback.message, Message):
        await callback.message.edit_text(
            text, reply_markup=habit_actions_kb(habit.id)
        )
    await callback.answer()


@router.callback_query(F.data.startswith(f"{CB_HABIT_DONE}:"))
async def done_habit(callback: CallbackQuery) -> None:
    habit = await _resolve_habit_from_callback(callback)
    if habit is None:
        return

    ok = await mark_done(habit.id, date.today())
    if ok:
        await callback.answer("Засчитано! 🔥", show_alert=False)
        text = (
            f"🌱 <b>{_escape(habit.name)}</b>\n\n"
            "✅ Готово на сегодня! Возвращайся завтра, чтобы продолжить серию."
        )
    else:
        await callback.answer("Уже отмечено сегодня", show_alert=True)
        text = (
            f"🌱 <b>{_escape(habit.name)}</b>\n\n"
            "ℹ️ Сегодня уже отмечено. Повторно за один день засчитать нельзя."
        )

    if isinstance(callback.message, Message):
        await callback.message.edit_text(
            text, reply_markup=habit_actions_kb(habit.id)
        )


@router.callback_query(F.data == CB_HABIT_BACK)
async def back_to_list(callback: CallbackQuery) -> None:
    if callback.from_user is None or not isinstance(callback.message, Message):
        await callback.answer()
        return

    user_id = await get_or_create_user(callback.from_user.id)
    habits = await list_habits(user_id)

    if not habits:
        await callback.message.edit_text(EMPTY_TEXT)
    else:
        await callback.message.edit_text(
            LIST_TITLE, reply_markup=habits_list_kb(habits)
        )
    await callback.answer()


async def _resolve_habit_from_callback(callback: CallbackQuery) -> Habit | None:
    """Парсит habit_id из callback_data и проверяет, что привычка принадлежит юзеру."""
    if callback.from_user is None or callback.data is None:
        await callback.answer()
        return None

    try:
        habit_id = int(callback.data.split(":", 2)[2])
    except (ValueError, IndexError):
        await callback.answer("Не понял запрос", show_alert=True)
        return None

    user_id = await get_or_create_user(callback.from_user.id)
    habit = await get_habit(habit_id, user_id)
    if habit is None:
        await callback.answer("Привычка не найдена", show_alert=True)
        return None
    return habit


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
