from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        extra='ignore',
        env_ignore_empty=True  # Игнорировать пустые переменные
    )

    # Telegram (с дефолтами для тестов)
    BOT_TOKEN: str = "test_token"
    REQUIRED_CHANNEL_ID: int = -1001234567890
    ADMIN_IDS: str = "123456789"

    # Nano Banana API (с дефолтом для тестов)
    NANOBANAN_API_KEY: str = "test_api_key"

    # Database
    DATABASE_PATH: str = "./database.db"

    # Media storage
    MEDIA_PATH: str = "./media"

    # Limits
    DEFAULT_DAILY_LIMIT: int = 0
    DEFAULT_HOURLY_LIMIT: int = 0

    # Rate limiting
    API_RATE_LIMIT: int = 10

    @property
    def admin_ids_list(self) -> List[int]:
        """Преобразует строку ID админов в список"""
        return [int(id_) for id_ in self.ADMIN_IDS.split(',') if id_.strip()]


settings = Settings()
