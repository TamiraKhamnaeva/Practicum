"""Все обработчики (роутеры) собираются здесь и подключаются в bot.py."""

from aiogram import Router

from . import add_habit, habits, start, stats


def build_root_router() -> Router:
    """Собирает один общий роутер из всех модулей-обработчиков."""
    root = Router(name="root")
    root.include_router(start.router)
    root.include_router(add_habit.router)
    root.include_router(habits.router)
    root.include_router(stats.router)
    return root


__all__ = ["build_root_router"]
