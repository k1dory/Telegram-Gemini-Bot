from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery
from aiogram.exceptions import TelegramBadRequest
import logging

logger = logging.getLogger(__name__)


class SubscriptionMiddleware(BaseMiddleware):
    """Middleware для проверки подписки на канал"""

    def __init__(self, channel_id: int, admin_ids: list[int]):
        """
        Args:
            channel_id: ID канала для проверки подписки
            admin_ids: Список ID администраторов (они освобождены от проверки)
        """
        self.channel_id = channel_id
        self.admin_ids = admin_ids
        super().__init__()

    async def __call__(
        self,
        handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
        event: Message | CallbackQuery,
        data: Dict[str, Any]
    ) -> Any:
        """Проверка подписки перед обработкой сообщения"""

        # Получаем user_id в зависимости от типа события
        if isinstance(event, Message):
            user_id = event.from_user.id
            bot = event.bot
        elif isinstance(event, CallbackQuery):
            user_id = event.from_user.id
            bot = event.bot
        else:
            return await handler(event, data)

        # Администраторы освобождены от проверки
        if user_id in self.admin_ids:
            return await handler(event, data)

        # TODO: ВРЕМЕННО ОТКЛЮЧЕНО! Включить после добавления бота в канал!
        # Пропускаем всех пользователей без проверки
        logger.info(f"Subscription check DISABLED for user {user_id}")
        return await handler(event, data)

        # Проверяем подписку
        try:
            member = await bot.get_chat_member(chat_id=self.channel_id, user_id=user_id)

            # Статусы, при которых пользователь считается подписанным
            allowed_statuses = ['member', 'administrator', 'creator']

            if member.status not in allowed_statuses:
                # Не подписан
                await self._send_subscription_required(event)
                return

        except TelegramBadRequest as e:
            logger.error(f"Error checking subscription for user {user_id}: {e}")
            # Если не можем проверить подписку, пропускаем (бот может не быть админом в канале)
            pass
        except Exception as e:
            logger.error(f"Unexpected error checking subscription: {e}")

        # Пользователь подписан или проверка не удалась - пропускаем дальше
        return await handler(event, data)

    async def _send_subscription_required(self, event: Message | CallbackQuery):
        """Отправить сообщение о необходимости подписки"""

        # Формируем ссылку на канал
        try:
            if isinstance(event, Message):
                bot = event.bot
                chat = await bot.get_chat(self.channel_id)
                channel_username = chat.username

                if channel_username:
                    channel_link = f"https://t.me/{channel_username}"
                else:
                    # Если у канала нет username, используем invite link
                    channel_link = f"https://t.me/c/{str(self.channel_id)[4:]}"

                text = (
                    "❌ Для использования бота необходимо подписаться на канал!\n\n"
                    f"📢 Канал: {channel_link}\n\n"
                    "После подписки отправьте /start заново."
                )

                await event.answer(text, disable_web_page_preview=True)

            elif isinstance(event, CallbackQuery):
                await event.answer(
                    "Для использования бота необходимо подписаться на канал!",
                    show_alert=True
                )

        except Exception as e:
            logger.error(f"Error sending subscription message: {e}")
            if isinstance(event, Message):
                await event.answer(
                    "❌ Для использования бота необходимо подписаться на канал!"
                )
