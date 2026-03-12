"""
Тесты для database модуля
"""
import pytest
from datetime import datetime


@pytest.mark.asyncio
async def test_create_user(db):
    """Тест создания пользователя"""
    user = await db.get_or_create_user(
        user_id=123456,
        username="testuser",
        first_name="Test",
        last_name="User"
    )

    assert user.id == 123456
    assert user.username == "testuser"
    assert user.first_name == "Test"
    assert user.total_generations == 0


@pytest.mark.asyncio
async def test_get_or_create_user_idempotent(db):
    """Тест что get_or_create_user идемпотентна"""
    user1 = await db.get_or_create_user(
        user_id=123456,
        username="testuser",
        first_name="Test"
    )

    user2 = await db.get_or_create_user(
        user_id=123456,
        username="testuser_updated",
        first_name="Test Updated"
    )

    assert user1.id == user2.id
    # Проверяем что данные обновились
    assert user2.username == "testuser_updated"
    assert user2.first_name == "Test Updated"


@pytest.mark.asyncio
async def test_update_user_limits(db):
    """Тест обновления лимитов пользователя"""
    await db.get_or_create_user(user_id=123456)

    success = await db.update_user_limits(
        user_id=123456,
        daily_limit=10,
        hourly_limit=5
    )

    assert success is True

    user = await db.get_user(123456)
    assert user.daily_limit == 10
    assert user.hourly_limit == 5


@pytest.mark.asyncio
async def test_check_user_limits_no_limits(db):
    """Тест проверки лимитов когда они не установлены"""
    await db.get_or_create_user(user_id=123456)

    allowed, msg = await db.check_user_limits(123456)

    assert allowed is True
    assert msg == "OK"


@pytest.mark.asyncio
async def test_check_user_limits_banned(db):
    """Тест проверки забаненного пользователя"""
    await db.get_or_create_user(user_id=123456)
    await db.update_user_limits(user_id=123456, is_banned=True)

    allowed, msg = await db.check_user_limits(123456)

    assert allowed is False
    assert "заблокированы" in msg


@pytest.mark.asyncio
async def test_add_message(db):
    """Тест добавления сообщения"""
    await db.get_or_create_user(user_id=123456)

    message = await db.add_message(
        user_id=123456,
        role="user",
        content="Test message"
    )

    assert message.user_id == 123456
    assert message.role == "user"
    assert message.content == "Test message"


@pytest.mark.asyncio
async def test_get_user_messages(db):
    """Тест получения истории сообщений"""
    await db.get_or_create_user(user_id=123456)

    await db.add_message(123456, "user", "Message 1")
    await db.add_message(123456, "assistant", "Response 1")
    await db.add_message(123456, "user", "Message 2")

    messages = await db.get_user_messages(123456, limit=10)

    assert len(messages) == 3
    assert messages[0].content == "Message 1"
    assert messages[2].content == "Message 2"


@pytest.mark.asyncio
async def test_create_generation(db):
    """Тест создания записи о генерации"""
    await db.get_or_create_user(user_id=123456)

    generation = await db.create_generation(
        user_id=123456,
        generation_type="image",
        prompt="A beautiful sunset",
        api_job_id="job_123"
    )

    assert generation.user_id == 123456
    assert generation.generation_type == "image"
    assert generation.prompt == "A beautiful sunset"
    assert generation.status == "pending"


@pytest.mark.asyncio
async def test_update_generation(db):
    """Тест обновления генерации"""
    await db.get_or_create_user(user_id=123456)

    generation = await db.create_generation(
        user_id=123456,
        generation_type="image",
        prompt="Test"
    )

    success = await db.update_generation(
        generation.id,
        status="completed",
        file_path="/path/to/file.png"
    )

    assert success is True

    # Проверяем что счетчик пользователя увеличился
    user = await db.get_user(123456)
    assert user.total_generations == 1


@pytest.mark.asyncio
async def test_get_stats(db):
    """Тест получения статистики"""
    await db.get_or_create_user(user_id=123456)
    await db.get_or_create_user(user_id=789012)

    gen1 = await db.create_generation(123456, "image", "Test 1")
    await db.update_generation(gen1.id, status="completed")

    gen2 = await db.create_generation(789012, "video", "Test 2")
    await db.update_generation(gen2.id, status="failed")

    stats = await db.get_stats()

    assert stats['total_users'] == 2
    assert stats['total_generations'] == 2
    assert stats['successful_generations'] == 1


@pytest.mark.asyncio
async def test_clear_user_history(db):
    """Тест очистки истории пользователя"""
    await db.get_or_create_user(user_id=123456)

    await db.add_message(123456, "user", "Msg 1")
    await db.add_message(123456, "user", "Msg 2")
    await db.add_message(123456, "user", "Msg 3")

    count = await db.clear_user_history(123456)

    assert count == 3

    messages = await db.get_user_messages(123456)
    assert len(messages) == 0
