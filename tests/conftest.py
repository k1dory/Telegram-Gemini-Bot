"""
Pytest конфигурация и фикстуры
"""
import pytest
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
import sys
from pathlib import Path

# Добавляем корневую директорию в путь
root_dir = Path(__file__).parent.parent
sys.path.insert(0, str(root_dir))

from database.models import Base
from database.database import Database
from api.nanobanan import NanoBananAPI
from bot.utils.rate_limiter import RateLimiter, RequestQueue


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def db():
    """Фикстура для тестовой БД (in-memory SQLite)"""
    database = Database("sqlite+aiosqlite:///:memory:")
    await database.init_db()
    yield database
    await database.close()


@pytest.fixture
def api_client():
    """Фикстура для API клиента"""
    return NanoBananAPI(api_key="test_api_key")


@pytest.fixture
async def rate_limiter():
    """Фикстура для rate limiter"""
    return RateLimiter(rate=10, per=60)


@pytest.fixture
async def request_queue(rate_limiter):
    """Фикстура для очереди запросов"""
    queue = RequestQueue(rate_limiter=rate_limiter, max_concurrent=2)
    await queue.start()
    yield queue
    await queue.stop()
