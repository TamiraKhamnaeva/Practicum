"""Команда /start: приветствие, регистрация пользователя, главное меню."""

from __future__ import annotations

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from database import get_or_create_user
from keyboards import main_menu

router = Router(name="start")

WELCOME_TEXT = (
    "👋 <b>Привет!</b>\n\n"
    "Я — <b>Трекер привычек</b>. Помогу тебе закрепить полезные дела:\n"
    "  • добавляй привычки\n"
    "  • отмечай выполнение раз в день\n"
    "  • смотри серии и проценты в статистике\n\n"
    "Выбери действие в меню ниже 👇"
)


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    if message.from_user is not None:
        await get_or_create_user(message.from_user.id)
    await message.answer(WELCOME_TEXT, reply_markup=main_menu())
