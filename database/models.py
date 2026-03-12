from datetime import datetime
from sqlalchemy import BigInteger, Integer, String, DateTime, Boolean, Text, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from typing import Optional, List


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = 'users'

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)  # Telegram user ID
    username: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    first_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    last_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Лимиты
    daily_limit: Mapped[int] = mapped_column(Integer, default=0)  # 0 = без лимита
    hourly_limit: Mapped[int] = mapped_column(Integer, default=0)  # 0 = без лимита
    is_banned: Mapped[bool] = mapped_column(Boolean, default=False)

    # Статистика
    total_generations: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_activity: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Отношения
    messages: Mapped[List["Message"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    generations: Mapped[List["Generation"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class Message(Base):
    __tablename__ = 'messages'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey('users.id', ondelete='CASCADE'), index=True)

    # Содержимое
    role: Mapped[str] = mapped_column(String(50))  # 'user' или 'assistant'
    content: Mapped[str] = mapped_column(Text)

    # Метаданные
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    # Отношения
    user: Mapped["User"] = relationship(back_populates="messages")


class Generation(Base):
    __tablename__ = 'generations'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey('users.id', ondelete='CASCADE'), index=True)

    # Тип генерации
    generation_type: Mapped[str] = mapped_column(String(50))  # 'image' или 'video'

    # Параметры запроса
    prompt: Mapped[str] = mapped_column(Text)

    # Результат
    file_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    file_id: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)  # Telegram file_id для быстрой отправки

    # Статус
    status: Mapped[str] = mapped_column(String(50), default='pending', index=True)  # pending, processing, completed, failed
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # API данные
    api_job_id: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)

    # Метаданные
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    # Отношения
    user: Mapped["User"] = relationship(back_populates="generations")
