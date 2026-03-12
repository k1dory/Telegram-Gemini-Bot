from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy import select, func, and_
from datetime import datetime, timedelta
from typing import Optional, List
import logging

from .models import Base, User, Message, Generation

logger = logging.getLogger(__name__)


class Database:
    """Класс для работы с базой данных"""

    def __init__(self, database_url: str):
        """
        Инициализация БД

        Args:
            database_url: URL базы данных (sqlite+aiosqlite:///path/to/db.db)
        """
        self.engine = create_async_engine(database_url, echo=False)
        self.async_session = async_sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False
        )

    async def init_db(self):
        """Создать таблицы"""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database initialized")

    async def get_session(self) -> AsyncSession:
        """Получить сессию БД"""
        return self.async_session()

    # ==================== USER METHODS ====================

    async def get_or_create_user(
        self,
        user_id: int,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
        daily_limit: int = 0,
        hourly_limit: int = 0
    ) -> User:
        """Получить или создать пользователя"""
        async with self.async_session() as session:
            result = await session.execute(select(User).where(User.id == user_id))
            user = result.scalar_one_or_none()

            if user is None:
                user = User(
                    id=user_id,
                    username=username,
                    first_name=first_name,
                    last_name=last_name,
                    daily_limit=daily_limit,
                    hourly_limit=hourly_limit
                )
                session.add(user)
                await session.commit()
                await session.refresh(user)
                logger.info(f"Created new user: {user_id}")
            else:
                # Обновляем информацию о пользователе
                user.username = username
                user.first_name = first_name
                user.last_name = last_name
                user.last_activity = datetime.utcnow()
                await session.commit()
                await session.refresh(user)

            return user

    async def get_user(self, user_id: int) -> Optional[User]:
        """Получить пользователя по ID"""
        async with self.async_session() as session:
            result = await session.execute(select(User).where(User.id == user_id))
            return result.scalar_one_or_none()

    async def update_user_limits(
        self,
        user_id: int,
        daily_limit: Optional[int] = None,
        hourly_limit: Optional[int] = None,
        is_banned: Optional[bool] = None
    ) -> bool:
        """Обновить лимиты пользователя"""
        async with self.async_session() as session:
            result = await session.execute(select(User).where(User.id == user_id))
            user = result.scalar_one_or_none()

            if user is None:
                return False

            if daily_limit is not None:
                user.daily_limit = daily_limit
            if hourly_limit is not None:
                user.hourly_limit = hourly_limit
            if is_banned is not None:
                user.is_banned = is_banned

            await session.commit()
            return True

    async def get_all_users(self) -> List[User]:
        """Получить всех пользователей"""
        async with self.async_session() as session:
            result = await session.execute(select(User))
            return list(result.scalars().all())

    async def check_user_limits(self, user_id: int) -> tuple[bool, str]:
        """
        Проверить, не превышены ли лимиты пользователя

        Returns:
            (allowed: bool, message: str)
        """
        async with self.async_session() as session:
            user = await session.get(User, user_id)

            if user is None:
                return True, "OK"

            if user.is_banned:
                return False, "Вы заблокированы"

            now = datetime.utcnow()

            # Проверка часового лимита
            if user.hourly_limit > 0:
                hour_ago = now - timedelta(hours=1)
                result = await session.execute(
                    select(func.count(Generation.id))
                    .where(
                        and_(
                            Generation.user_id == user_id,
                            Generation.created_at >= hour_ago,
                            Generation.status == 'completed'
                        )
                    )
                )
                hourly_count = result.scalar()

                if hourly_count >= user.hourly_limit:
                    return False, f"Превышен часовой лимит ({user.hourly_limit} генераций/час)"

            # Проверка дневного лимита
            if user.daily_limit > 0:
                day_ago = now - timedelta(days=1)
                result = await session.execute(
                    select(func.count(Generation.id))
                    .where(
                        and_(
                            Generation.user_id == user_id,
                            Generation.created_at >= day_ago,
                            Generation.status == 'completed'
                        )
                    )
                )
                daily_count = result.scalar()

                if daily_count >= user.daily_limit:
                    return False, f"Превышен дневной лимит ({user.daily_limit} генераций/день)"

            return True, "OK"

    # ==================== MESSAGE METHODS ====================

    async def add_message(self, user_id: int, role: str, content: str) -> Message:
        """Добавить сообщение в историю"""
        async with self.async_session() as session:
            message = Message(
                user_id=user_id,
                role=role,
                content=content
            )
            session.add(message)
            await session.commit()
            await session.refresh(message)
            return message

    async def get_user_messages(
        self,
        user_id: int,
        limit: int = 50
    ) -> List[Message]:
        """Получить историю сообщений пользователя"""
        async with self.async_session() as session:
            result = await session.execute(
                select(Message)
                .where(Message.user_id == user_id)
                .order_by(Message.created_at.desc())
                .limit(limit)
            )
            messages = list(result.scalars().all())
            return list(reversed(messages))  # Вернуть в хронологическом порядке

    async def clear_user_history(self, user_id: int) -> int:
        """Очистить историю пользователя"""
        async with self.async_session() as session:
            result = await session.execute(
                select(Message).where(Message.user_id == user_id)
            )
            messages = result.scalars().all()
            count = len(messages)

            for message in messages:
                await session.delete(message)

            await session.commit()
            return count

    # ==================== GENERATION METHODS ====================

    async def create_generation(
        self,
        user_id: int,
        generation_type: str,
        prompt: str,
        api_job_id: Optional[str] = None
    ) -> Generation:
        """Создать запись о генерации"""
        async with self.async_session() as session:
            generation = Generation(
                user_id=user_id,
                generation_type=generation_type,
                prompt=prompt,
                api_job_id=api_job_id,
                status='pending'
            )
            session.add(generation)
            await session.commit()
            await session.refresh(generation)
            return generation

    async def update_generation(
        self,
        generation_id: int,
        status: Optional[str] = None,
        file_path: Optional[str] = None,
        file_id: Optional[str] = None,
        error_message: Optional[str] = None,
        api_job_id: Optional[str] = None
    ) -> bool:
        """Обновить статус генерации"""
        async with self.async_session() as session:
            generation = await session.get(Generation, generation_id)

            if generation is None:
                return False

            if status is not None:
                generation.status = status
                if status == 'completed':
                    generation.completed_at = datetime.utcnow()
                    # Увеличить счетчик у пользователя
                    user = await session.get(User, generation.user_id)
                    if user:
                        user.total_generations += 1

            if file_path is not None:
                generation.file_path = file_path
            if file_id is not None:
                generation.file_id = file_id
            if error_message is not None:
                generation.error_message = error_message
            if api_job_id is not None:
                generation.api_job_id = api_job_id

            await session.commit()
            return True

    async def get_generation(self, generation_id: int) -> Optional[Generation]:
        """Получить генерацию по ID"""
        async with self.async_session() as session:
            return await session.get(Generation, generation_id)

    async def get_user_generations(
        self,
        user_id: int,
        limit: int = 20
    ) -> List[Generation]:
        """Получить историю генераций пользователя"""
        async with self.async_session() as session:
            result = await session.execute(
                select(Generation)
                .where(Generation.user_id == user_id)
                .order_by(Generation.created_at.desc())
                .limit(limit)
            )
            return list(result.scalars().all())

    async def get_stats(self) -> dict:
        """Получить статистику по боту"""
        async with self.async_session() as session:
            # Всего пользователей
            users_count = await session.execute(select(func.count(User.id)))
            total_users = users_count.scalar()

            # Всего генераций
            gens_count = await session.execute(select(func.count(Generation.id)))
            total_generations = gens_count.scalar()

            # Успешных генераций
            success_count = await session.execute(
                select(func.count(Generation.id))
                .where(Generation.status == 'completed')
            )
            successful_generations = success_count.scalar()

            # Активных пользователей за последние 24 часа
            day_ago = datetime.utcnow() - timedelta(days=1)
            active_users = await session.execute(
                select(func.count(User.id))
                .where(User.last_activity >= day_ago)
            )
            active_24h = active_users.scalar()

            return {
                'total_users': total_users,
                'total_generations': total_generations,
                'successful_generations': successful_generations,
                'active_users_24h': active_24h
            }

    async def close(self):
        """Закрыть соединение с БД"""
        await self.engine.dispose()
