from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def get_main_menu() -> InlineKeyboardMarkup:
    """Главное меню бота"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🖼 Генерация изображения", callback_data="generate_image")
        ],
        [
            InlineKeyboardButton(text="🎬 Генерация видео", callback_data="generate_video")
        ],
        [
            InlineKeyboardButton(text="📊 Моя статистика", callback_data="my_stats"),
            InlineKeyboardButton(text="📜 История", callback_data="history")
        ],
        [
            InlineKeyboardButton(text="❓ Помощь", callback_data="help")
        ]
    ])
    return keyboard


def get_video_generation_menu() -> InlineKeyboardMarkup:
    """Меню выбора типа генерации видео"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📝 Видео из текста", callback_data="video_from_text")
        ],
        [
            InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_main")
        ]
    ])
    return keyboard


def get_cancel_button() -> InlineKeyboardMarkup:
    """Кнопка отмены"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="❌ Отмена", callback_data="cancel")
        ]
    ])
    return keyboard


def get_back_button() -> InlineKeyboardMarkup:
    """Кнопка назад"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="◀️ Назад в меню", callback_data="back_to_main")
        ]
    ])
    return keyboard


def get_admin_menu() -> InlineKeyboardMarkup:
    """Меню администратора"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📊 Статистика бота", callback_data="admin_stats")
        ],
        [
            InlineKeyboardButton(text="👥 Список пользователей", callback_data="admin_users")
        ],
        [
            InlineKeyboardButton(text="⚙️ Управление лимитами", callback_data="admin_limits")
        ],
        [
            InlineKeyboardButton(text="🚫 Банлист", callback_data="admin_bans")
        ],
        [
            InlineKeyboardButton(text="◀️ Закрыть", callback_data="close")
        ]
    ])
    return keyboard


def get_user_management_buttons(user_id: int) -> InlineKeyboardMarkup:
    """Кнопки управления пользователем"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="⚙️ Изменить лимиты",
                callback_data=f"admin_set_limits_{user_id}"
            )
        ],
        [
            InlineKeyboardButton(
                text="🚫 Забанить",
                callback_data=f"admin_ban_{user_id}"
            ),
            InlineKeyboardButton(
                text="✅ Разбанить",
                callback_data=f"admin_unban_{user_id}"
            )
        ],
        [
            InlineKeyboardButton(text="◀️ Назад", callback_data="admin_users")
        ]
    ])
    return keyboard


def get_close_button() -> InlineKeyboardMarkup:
    """Кнопка закрытия"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="❌ Закрыть", callback_data="close")
        ]
    ])
    return keyboard
