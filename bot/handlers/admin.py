from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import logging

from ..keyboards import get_admin_menu, get_user_management_buttons, get_close_button
from ..config import settings

logger = logging.getLogger(__name__)

router = Router()


class AdminSetLimits(StatesGroup):
    waiting_for_user_id = State()
    waiting_for_limits = State()


# ==================== ADMIN COMMAND ====================

@router.message(Command("admin"))
async def cmd_admin(message: Message):
    """Команда /admin - только для администраторов"""
    if message.from_user.id not in settings.admin_ids_list:
        await message.answer("❌ У вас нет доступа к админ-панели.")
        return

    await message.answer(
        "⚙️ <b>Панель администратора</b>\n\n"
        "Выберите действие:",
        reply_markup=get_admin_menu(),
        parse_mode="HTML"
    )


# ==================== ADMIN CALLBACKS ====================

@router.callback_query(F.data == "admin_stats")
async def callback_admin_stats(callback: CallbackQuery, db):
    """Статистика бота"""
    if callback.from_user.id not in settings.admin_ids_list:
        await callback.answer("❌ Доступ запрещен", show_alert=True)
        return

    stats = await db.get_stats()

    stats_text = (
        "📊 <b>Статистика бота</b>\n\n"
        f"👥 Всего пользователей: {stats['total_users']}\n"
        f"🎨 Всего генераций: {stats['total_generations']}\n"
        f"✅ Успешных генераций: {stats['successful_generations']}\n"
        f"📈 Активных за 24ч: {stats['active_users_24h']}\n"
    )

    await callback.message.edit_text(
        text=stats_text,
        reply_markup=get_admin_menu(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "admin_users")
async def callback_admin_users(callback: CallbackQuery, db):
    """Список пользователей"""
    if callback.from_user.id not in settings.admin_ids_list:
        await callback.answer("❌ Доступ запрещен", show_alert=True)
        return

    users = await db.get_all_users()

    if not users:
        await callback.message.edit_text(
            "👥 Пользователей пока нет.",
            reply_markup=get_admin_menu(),
            parse_mode="HTML"
        )
        await callback.answer()
        return

    # Показываем первых 20 пользователей
    users_text = "👥 <b>Список пользователей</b> (последние 20)\n\n"

    for user in users[-20:]:
        status = "🚫" if user.is_banned else "✅"
        limits_info = ""

        if user.daily_limit > 0 or user.hourly_limit > 0:
            limits_info = f" (D:{user.daily_limit}/H:{user.hourly_limit})"

        users_text += (
            f"{status} <code>{user.id}</code> - "
            f"{user.first_name or 'Unknown'}"
            f"{limits_info}\n"
            f"   📊 Генераций: {user.total_generations}\n\n"
        )

    users_text += "\nИспользуйте /setlimits [user_id] для настройки лимитов"

    await callback.message.edit_text(
        text=users_text,
        reply_markup=get_admin_menu(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "admin_limits")
async def callback_admin_limits(callback: CallbackQuery, state: FSMContext):
    """Управление лимитами"""
    if callback.from_user.id not in settings.admin_ids_list:
        await callback.answer("❌ Доступ запрещен", show_alert=True)
        return

    await state.set_state(AdminSetLimits.waiting_for_user_id)

    await callback.message.edit_text(
        "⚙️ <b>Управление лимитами</b>\n\n"
        "Отправьте ID пользователя для изменения лимитов.\n\n"
        "Или отправьте /cancel для отмены.",
        parse_mode="HTML"
    )
    await callback.answer()


@router.message(AdminSetLimits.waiting_for_user_id)
async def process_user_id_for_limits(message: Message, state: FSMContext, db):
    """Получение ID пользователя для настройки лимитов"""
    if message.from_user.id not in settings.admin_ids_list:
        await message.answer("❌ Доступ запрещен")
        await state.clear()
        return

    try:
        user_id = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Неверный формат ID. Отправьте число.")
        return

    # Проверяем существование пользователя
    user = await db.get_user(user_id)
    if not user:
        await message.answer("❌ Пользователь с таким ID не найден.")
        return

    await state.update_data(target_user_id=user_id)
    await state.set_state(AdminSetLimits.waiting_for_limits)

    current_limits = f"Текущие: D:{user.daily_limit}, H:{user.hourly_limit}"

    await message.answer(
        f"⚙️ Настройка лимитов для пользователя <code>{user_id}</code>\n"
        f"{current_limits}\n\n"
        "Отправьте лимиты в формате:\n"
        "<code>daily hourly</code>\n\n"
        "Например:\n"
        "<code>10 5</code> - 10 в день, 5 в час\n"
        "<code>0 0</code> - без лимитов\n\n"
        "Или /cancel для отмены.",
        parse_mode="HTML"
    )


@router.message(AdminSetLimits.waiting_for_limits)
async def process_limits(message: Message, state: FSMContext, db):
    """Применение лимитов"""
    if message.from_user.id not in settings.admin_ids_list:
        await message.answer("❌ Доступ запрещен")
        await state.clear()
        return

    try:
        parts = message.text.strip().split()
        if len(parts) != 2:
            raise ValueError("Неверный формат")

        daily_limit = int(parts[0])
        hourly_limit = int(parts[1])

        if daily_limit < 0 or hourly_limit < 0:
            raise ValueError("Лимиты не могут быть отрицательными")

    except ValueError as e:
        await message.answer(
            f"❌ Ошибка: {e}\n\n"
            "Отправьте два числа через пробел:\n"
            "<code>daily hourly</code>",
            parse_mode="HTML"
        )
        return

    # Получаем ID пользователя из состояния
    data = await state.get_data()
    user_id = data.get('target_user_id')

    # Обновляем лимиты
    success = await db.update_user_limits(
        user_id=user_id,
        daily_limit=daily_limit,
        hourly_limit=hourly_limit
    )

    if success:
        await message.answer(
            f"✅ Лимиты обновлены для пользователя <code>{user_id}</code>:\n"
            f"📅 Дневной лимит: {daily_limit}\n"
            f"⏰ Часовой лимит: {hourly_limit}",
            reply_markup=get_admin_menu(),
            parse_mode="HTML"
        )
    else:
        await message.answer(
            "❌ Ошибка обновления лимитов.",
            reply_markup=get_admin_menu()
        )

    await state.clear()


@router.callback_query(F.data.startswith("admin_ban_"))
async def callback_admin_ban(callback: CallbackQuery, db):
    """Забанить пользователя"""
    if callback.from_user.id not in settings.admin_ids_list:
        await callback.answer("❌ Доступ запрещен", show_alert=True)
        return

    user_id = int(callback.data.split("_")[-1])

    success = await db.update_user_limits(user_id=user_id, is_banned=True)

    if success:
        await callback.answer(f"✅ Пользователь {user_id} заблокирован")
        await callback.message.edit_text(
            f"✅ Пользователь <code>{user_id}</code> заблокирован",
            reply_markup=get_admin_menu(),
            parse_mode="HTML"
        )
    else:
        await callback.answer("❌ Ошибка блокировки", show_alert=True)


@router.callback_query(F.data.startswith("admin_unban_"))
async def callback_admin_unban(callback: CallbackQuery, db):
    """Разбанить пользователя"""
    if callback.from_user.id not in settings.admin_ids_list:
        await callback.answer("❌ Доступ запрещен", show_alert=True)
        return

    user_id = int(callback.data.split("_")[-1])

    success = await db.update_user_limits(user_id=user_id, is_banned=False)

    if success:
        await callback.answer(f"✅ Пользователь {user_id} разблокирован")
        await callback.message.edit_text(
            f"✅ Пользователь <code>{user_id}</code> разблокирован",
            reply_markup=get_admin_menu(),
            parse_mode="HTML"
        )
    else:
        await callback.answer("❌ Ошибка разблокировки", show_alert=True)


@router.callback_query(F.data == "admin_bans")
async def callback_admin_bans(callback: CallbackQuery, db):
    """Список забаненных пользователей"""
    if callback.from_user.id not in settings.admin_ids_list:
        await callback.answer("❌ Доступ запрещен", show_alert=True)
        return

    users = await db.get_all_users()
    banned_users = [u for u in users if u.is_banned]

    if not banned_users:
        await callback.message.edit_text(
            "🚫 Забаненных пользователей нет.",
            reply_markup=get_admin_menu()
        )
        await callback.answer()
        return

    bans_text = "🚫 <b>Список забаненных пользователей</b>\n\n"

    for user in banned_users:
        bans_text += (
            f"<code>{user.id}</code> - {user.first_name or 'Unknown'}\n"
            f"   📅 С: {user.created_at.strftime('%d.%m.%Y')}\n\n"
        )

    await callback.message.edit_text(
        text=bans_text,
        reply_markup=get_admin_menu(),
        parse_mode="HTML"
    )
    await callback.answer()


# ==================== ADMIN COMMANDS ====================

@router.message(Command("setlimits"))
async def cmd_setlimits(message: Message, state: FSMContext):
    """Команда для быстрой настройки лимитов"""
    if message.from_user.id not in settings.admin_ids_list:
        await message.answer("❌ У вас нет доступа к этой команде.")
        return

    await state.set_state(AdminSetLimits.waiting_for_user_id)

    await message.answer(
        "⚙️ <b>Управление лимитами</b>\n\n"
        "Отправьте ID пользователя.",
        parse_mode="HTML"
    )


@router.message(Command("ban"))
async def cmd_ban(message: Message, db):
    """Забанить пользователя"""
    if message.from_user.id not in settings.admin_ids_list:
        await message.answer("❌ У вас нет доступа к этой команде.")
        return

    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer(
            "❌ Использование: /ban [user_id]\n"
            "Например: /ban 123456789"
        )
        return

    try:
        user_id = int(args[1])
    except ValueError:
        await message.answer("❌ Неверный формат ID.")
        return

    success = await db.update_user_limits(user_id=user_id, is_banned=True)

    if success:
        await message.answer(f"✅ Пользователь <code>{user_id}</code> заблокирован", parse_mode="HTML")
    else:
        await message.answer("❌ Пользователь не найден.")


@router.message(Command("unban"))
async def cmd_unban(message: Message, db):
    """Разбанить пользователя"""
    if message.from_user.id not in settings.admin_ids_list:
        await message.answer("❌ У вас нет доступа к этой команде.")
        return

    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer(
            "❌ Использование: /unban [user_id]\n"
            "Например: /unban 123456789"
        )
        return

    try:
        user_id = int(args[1])
    except ValueError:
        await message.answer("❌ Неверный формат ID.")
        return

    success = await db.update_user_limits(user_id=user_id, is_banned=False)

    if success:
        await message.answer(f"✅ Пользователь <code>{user_id}</code> разблокирован", parse_mode="HTML")
    else:
        await message.answer("❌ Пользователь не найден.")
