"""FSM-сценарий добавления новой привычки.

1) Пользователь нажимает кнопку «➕ Добавить привычку».
2) Бот переходит в состояние ожидания названия.
3) Пользователь пишет название → бот сохраняет его в БД.
"""

from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, ReplyKeyboardRemove

from database import add_habit, get_or_create_user
from keyboards import BTN_ADD, main_menu

router = Router(name="add_habit")

MAX_NAME_LEN = 64
CANCEL_WORDS = {"/cancel", "отмена", "❌ отмена"}


class AddHabit(StatesGroup):
    waiting_for_name = State()


@router.message(F.text == BTN_ADD)
@router.message(Command("add"))
async def start_adding(message: Message, state: FSMContext) -> None:
    await state.set_state(AddHabit.waiting_for_name)
    await message.answer(
        "✏️ Напиши название новой привычки одним сообщением.\n\n"
        "<i>Например: «Пить воду», «Зарядка», «Чтение 20 минут».</i>\n\n"
        "Чтобы отменить — отправь /cancel.",
        reply_markup=ReplyKeyboardRemove(),
    )


@router.message(AddHabit.waiting_for_name, F.text.lower().in_(CANCEL_WORDS))
async def cancel_adding(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Окей, отменил.", reply_markup=main_menu())


@router.message(AddHabit.waiting_for_name, F.text)
async def save_habit(message: Message, state: FSMContext) -> None:
    name = (message.text or "").strip()

    if not name:
        await message.answer("Название не может быть пустым. Попробуй ещё раз.")
        return

    if len(name) > MAX_NAME_LEN:
        await message.answer(
            f"Слишком длинное название (максимум {MAX_NAME_LEN} символов). "
            "Сократи и пришли ещё раз."
        )
        return

    if message.from_user is None:
        await state.clear()
        return

    user_id = await get_or_create_user(message.from_user.id)
    await add_habit(user_id, name)
    await state.clear()

    await message.answer(
        f"✅ Привычка <b>{_escape(name)}</b> добавлена!\n\n"
        "Открой «📋 Мои привычки», чтобы отмечать её выполнение.",
        reply_markup=main_menu(),
    )


@router.message(AddHabit.waiting_for_name)
async def reject_non_text(message: Message) -> None:
    await message.answer("Жду текстовое название привычки. Или отправь /cancel.")


def _escape(text: str) -> str:
    """Экранирует HTML-спецсимволы, чтобы parse_mode=HTML не сломался."""
    return (
        text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    )
