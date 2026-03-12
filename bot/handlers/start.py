from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
import logging

from ..keyboards import get_main_menu, get_back_button, get_close_button

logger = logging.getLogger(__name__)

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    """Обработчик команды /start"""
    # Очищаем состояние при старте
    await state.clear()

    user = message.from_user
    logger.info(f"User {user.id} ({user.username}) started the bot")

    welcome_text = (
        f"👋 Привет, {user.first_name}!\n\n"
        "🤖 Я бот для генерации изображений и видео с помощью Nano Banana Pro API.\n\n"
        "✨ Что я умею:\n"
        "• 🖼 Генерировать изображения из текста\n"
        "• 🎬 Создавать видео из текста\n"
        "Выберите действие в меню ниже:"
    )

    await message.answer(
        text=welcome_text,
        reply_markup=get_main_menu()
    )


@router.message(Command("help"))
async def cmd_help(message: Message):
    """Обработчик команды /help"""
    help_text = (
        "📖 <b>Помощь по использованию бота</b>\n\n"
        "<b>🖼 Генерация изображения:</b>\n"
        "1. Нажмите кнопку 'Генерация изображения'\n"
        "2. Отправьте текстовое описание того, что хотите увидеть\n"
        "3. Дождитесь результата\n\n"
        "<b>🎬 Генерация видео из текста:</b>\n"
        "1. Нажмите 'Генерация видео' → 'Видео из текста'\n"
        "2. Отправьте описание сцены\n"
        "3. Видео будет сгенерировано (это может занять несколько минут)\n\n"
        "<b>📊 Статистика:</b>\n"
        "Просмотрите свою статистику использования бота\n\n"
        "<b>📜 История:</b>\n"
        "Посмотрите историю ваших генераций\n\n"
        "<b>⚙️ Команды:</b>\n"
        "/start - Главное меню\n"
        "/help - Эта справка\n"
        "/cancel - Отменить текущую операцию\n\n"
        "❓ Если возникли проблемы, обратитесь к администратору."
    )

    await message.answer(
        text=help_text,
        reply_markup=get_back_button(),
        parse_mode="HTML"
    )


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext):
    """Обработчик команды /cancel"""
    current_state = await state.get_state()

    if current_state is None:
        await message.answer(
            "❌ Нет активных операций для отмены.",
            reply_markup=get_main_menu()
        )
        return

    await state.clear()
    await message.answer(
        "✅ Операция отменена.",
        reply_markup=get_main_menu()
    )


# ==================== CALLBACK HANDLERS ====================

@router.callback_query(F.data == "back_to_main")
async def callback_back_to_main(callback: CallbackQuery, state: FSMContext):
    """Возврат в главное меню"""
    await state.clear()

    await callback.message.edit_text(
        "🏠 Главное меню\n\nВыберите действие:",
        reply_markup=get_main_menu()
    )
    await callback.answer()


@router.callback_query(F.data == "help")
async def callback_help(callback: CallbackQuery):
    """Показать справку через callback"""
    help_text = (
        "📖 <b>Помощь по использованию бота</b>\n\n"
        "<b>🖼 Генерация изображения:</b>\n"
        "Нажмите соответствующую кнопку и отправьте описание\n\n"
        "<b>🎬 Генерация видео:</b>\n"
        "<b>📊 Статистика:</b>\n"
        "Просмотр вашей статистики использования\n\n"
        "<b>📜 История:</b>\n"
        "История ваших генераций\n\n"
        "❓ При проблемах обратитесь к администратору."
    )

    await callback.message.edit_text(
        text=help_text,
        reply_markup=get_back_button(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "cancel")
async def callback_cancel(callback: CallbackQuery, state: FSMContext):
    """Отмена операции через callback"""
    await state.clear()

    await callback.message.edit_text(
        "✅ Операция отменена.\n\n🏠 Главное меню:",
        reply_markup=get_main_menu()
    )
    await callback.answer()


@router.callback_query(F.data == "close")
async def callback_close(callback: CallbackQuery):
    """Закрыть сообщение"""
    await callback.message.delete()
    await callback.answer()


@router.callback_query(F.data == "my_stats")
async def callback_my_stats(callback: CallbackQuery, db):
    """Показать статистику пользователя"""
    user = await db.get_user(callback.from_user.id)

    if not user:
        await callback.answer("Ошибка получения данных", show_alert=True)
        return

    # Получаем последние генерации
    generations = await db.get_user_generations(user.id, limit=10)
    completed_count = sum(1 for g in generations if g.status == 'completed')

    stats_text = (
        f"📊 <b>Ваша статистика</b>\n\n"
        f"👤 Пользователь: {user.first_name or 'Unknown'}\n"
        f"🆔 ID: <code>{user.id}</code>\n"
        f"📅 Регистрация: {user.created_at.strftime('%d.%m.%Y')}\n\n"
        f"🎨 Всего генераций: {user.total_generations}\n"
        f"✅ Успешных из последних 10: {completed_count}\n\n"
    )

    # Лимиты
    if user.daily_limit > 0 or user.hourly_limit > 0:
        stats_text += "<b>⚙️ Ваши лимиты:</b>\n"
        if user.hourly_limit > 0:
            stats_text += f"⏰ В час: {user.hourly_limit}\n"
        if user.daily_limit > 0:
            stats_text += f"📅 В день: {user.daily_limit}\n"
    else:
        stats_text += "♾ Лимиты: Не установлены\n"

    await callback.message.edit_text(
        text=stats_text,
        reply_markup=get_back_button(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "history")
async def callback_history(callback: CallbackQuery, db):
    """Показать историю генераций"""
    generations = await db.get_user_generations(callback.from_user.id, limit=10)

    if not generations:
        await callback.message.edit_text(
            "📜 У вас пока нет истории генераций.\n\nНачните создавать изображения и видео!",
            reply_markup=get_back_button()
        )
        await callback.answer()
        return

    history_text = "📜 <b>Последние 10 генераций:</b>\n\n"

    for i, gen in enumerate(generations, 1):
        status_emoji = {
            'completed': '✅',
            'failed': '❌',
            'processing': '⏳',
            'pending': '🕒'
        }.get(gen.status, '❓')

        gen_type_emoji = '🖼' if gen.generation_type == 'image' else '🎬'

        # Обрезаем промпт если он слишком длинный
        prompt = gen.prompt[:50] + '...' if len(gen.prompt) > 50 else gen.prompt

        history_text += (
            f"{i}. {status_emoji} {gen_type_emoji} <code>{prompt}</code>\n"
            f"   📅 {gen.created_at.strftime('%d.%m %H:%M')}\n\n"
        )

    await callback.message.edit_text(
        text=history_text,
        reply_markup=get_back_button(),
        parse_mode="HTML"
    )
    await callback.answer()
