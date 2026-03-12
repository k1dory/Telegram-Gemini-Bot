"""
Тесты для конфигурации
"""
import pytest
import os
from bot.config import Settings


def test_settings_admin_ids_list(monkeypatch):
    """Тест парсинга списка ID администраторов"""
    monkeypatch.setenv("BOT_TOKEN", "test_token")
    monkeypatch.setenv("NANOBANAN_API_KEY", "test_key")
    monkeypatch.setenv("REQUIRED_CHANNEL_ID", "-1001234567890")
    monkeypatch.setenv("ADMIN_IDS", "123,456,789")

    settings = Settings()

    assert settings.admin_ids_list == [123, 456, 789]


def test_settings_admin_ids_with_spaces(monkeypatch):
    """Тест парсинга ID с пробелами"""
    monkeypatch.setenv("BOT_TOKEN", "test_token")
    monkeypatch.setenv("NANOBANAN_API_KEY", "test_key")
    monkeypatch.setenv("REQUIRED_CHANNEL_ID", "-1001234567890")
    monkeypatch.setenv("ADMIN_IDS", "123 , 456 , 789")

    settings = Settings()

    assert settings.admin_ids_list == [123, 456, 789]


def test_settings_defaults(monkeypatch):
    """Тест значений по умолчанию"""
    monkeypatch.setenv("BOT_TOKEN", "test_token")
    monkeypatch.setenv("NANOBANAN_API_KEY", "test_key")
    monkeypatch.setenv("REQUIRED_CHANNEL_ID", "-1001234567890")
    monkeypatch.setenv("ADMIN_IDS", "123")

    settings = Settings()

    assert settings.DATABASE_PATH == "./database.db"
    assert settings.MEDIA_PATH == "./media"
    assert settings.DEFAULT_DAILY_LIMIT == 0
    assert settings.DEFAULT_HOURLY_LIMIT == 0
    assert settings.API_RATE_LIMIT == 10


def test_settings_custom_values(monkeypatch):
    """Тест кастомных значений"""
    monkeypatch.setenv("BOT_TOKEN", "test_token")
    monkeypatch.setenv("NANOBANAN_API_KEY", "test_key")
    monkeypatch.setenv("REQUIRED_CHANNEL_ID", "-1001234567890")
    monkeypatch.setenv("ADMIN_IDS", "123")
    monkeypatch.setenv("DATABASE_PATH", "/custom/path/db.sqlite")
    monkeypatch.setenv("DEFAULT_DAILY_LIMIT", "50")
    monkeypatch.setenv("API_RATE_LIMIT", "20")

    settings = Settings()

    assert settings.DATABASE_PATH == "/custom/path/db.sqlite"
    assert settings.DEFAULT_DAILY_LIMIT == 50
    assert settings.API_RATE_LIMIT == 20
