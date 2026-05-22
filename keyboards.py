"""Все клавиатуры бота собраны в одном месте.

Reply-клавиатура — главное меню (всегда видно внизу чата).
Inline-клавиатуры — встроенные кнопки под сообщениями (для списков и действий).
"""

from __future__ import annotations

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from database import Habit

BTN_ADD = "➕ Добавить привычку"
BTN_LIST = "📋 Мои привычки"
BTN_STATS = "📈 Статистика"

CB_HABIT_OPEN = "habit:open"
CB_HABIT_DONE = "habit:done"
CB_HABIT_BACK = "habit:back"


def main_menu() -> ReplyKeyboardMarkup:
    """Главное меню — три кнопки внизу экрана."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_ADD)],
            [KeyboardButton(text=BTN_LIST), KeyboardButton(text=BTN_STATS)],
        ],
        resize_keyboard=True,
        input_field_placeholder="Выбери действие",
    )


def habits_list_kb(habits: list[Habit]) -> InlineKeyboardMarkup:
    """Список привычек: каждая привычка — отдельная inline-кнопка."""
    rows = [
        [
            InlineKeyboardButton(
                text=habit.name,
                callback_data=f"{CB_HABIT_OPEN}:{habit.id}",
            )
        ]
        for habit in habits
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def habit_actions_kb(habit_id: int) -> InlineKeyboardMarkup:
    """Экран одной привычки: «Выполнено за сегодня» и «Назад»."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Выполнено за сегодня",
                    callback_data=f"{CB_HABIT_DONE}:{habit_id}",
                )
            ],
            [
                InlineKeyboardButton(
                    text="⬅ Назад к списку",
                    callback_data=CB_HABIT_BACK,
                )
            ],
        ]
    )
