import asyncio
import logging
import sys
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand

from .config import settings
from .middlewares import SubscriptionMiddleware
from .handlers import start, generate, admin
from database import Database
from api import NanoBananAPI
from .utils import RateLimiter, RequestQueue


# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('bot.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


async def set_bot_commands(bot: Bot):
    """Установить команды бота"""
    commands = [
        BotCommand(command="start", description="🏠 Главное меню"),
        BotCommand(command="help", description="❓ Помощь"),
        BotCommand(command="cancel", description="❌ Отменить операцию"),
        BotCommand(command="admin", description="⚙️ Админ-панель (только для админов)")
    ]
    await bot.set_my_commands(commands)
    logger.info("Bot commands set successfully")


async def main():
    """Главная функция запуска бота"""
    logger.info("Starting Nano Banana Bot...")

    # Инициализация бота
    bot = Bot(
        token=settings.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    dp = Dispatcher()

    # Инициализация базы данных
    db_url = f"sqlite+aiosqlite:///{settings.DATABASE_PATH}"
    db = Database(db_url)
    await db.init_db()
    logger.info(f"Database initialized: {settings.DATABASE_PATH}")

    # Инициализация API клиента
    api = NanoBananAPI(api_key=settings.NANOBANAN_API_KEY)
    logger.info("API client initialized")

    # Создаем директорию для медиа файлов
    import os
    os.makedirs(settings.MEDIA_PATH, exist_ok=True)
    logger.info(f"Media directory ensured: {settings.MEDIA_PATH}")

    # Инициализация rate limiter и очереди
    rate_limiter = RateLimiter(rate=settings.API_RATE_LIMIT, per=60)
    queue = RequestQueue(rate_limiter=rate_limiter, max_concurrent=3)
    await queue.start()
    logger.info(f"Request queue started (rate: {settings.API_RATE_LIMIT}/min)")

    # ВАЖНО: Порядок регистрации middleware имеет значение!
    # Middleware выполняются снаружи внутрь (outer -> inner)
    # Регистрируем в порядке: inject_dependencies -> create_user -> subscription

    # 1. Middleware для передачи зависимостей (должен быть первым!)
    @dp.message.middleware()
    @dp.callback_query.middleware()
    async def inject_dependencies(handler, event, data):
        """Внедрение зависимостей в хендлеры"""
        data['db'] = db
        data['api'] = api
        data['queue'] = queue
        return await handler(event, data)

    # 2. Создаем пользователя (требует db из inject_dependencies)
    @dp.message.middleware()
    async def create_user_middleware(handler, event, data):
        """Middleware для создания/обновления пользователя"""
        user = event.from_user
        db_instance = data.get('db')
        if db_instance:
            await db_instance.get_or_create_user(
                user_id=user.id,
                username=user.username,
                first_name=user.first_name,
                last_name=user.last_name,
                daily_limit=settings.DEFAULT_DAILY_LIMIT,
                hourly_limit=settings.DEFAULT_HOURLY_LIMIT
            )
        return await handler(event, data)

    # 3. Проверка подписки (должна быть последней, после создания user)
    subscription_middleware = SubscriptionMiddleware(
        channel_id=settings.REQUIRED_CHANNEL_ID,
        admin_ids=settings.admin_ids_list
    )
    dp.message.middleware(subscription_middleware)
    dp.callback_query.middleware(subscription_middleware)
    logger.info("All middlewares registered in correct order")

    # Регистрация роутеров
    dp.include_router(start.router)
    dp.include_router(generate.router)
    dp.include_router(admin.router)
    logger.info("All routers registered")

    # Установить команды бота
    await set_bot_commands(bot)

    logger.info("Bot is ready! Starting polling...")

    try:
        # Запуск polling
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        # Cleanup
        logger.info("Shutting down...")
        await queue.stop()
        await api.close()
        await db.close()
        await bot.session.close()
        logger.info("Bot stopped successfully")


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)
