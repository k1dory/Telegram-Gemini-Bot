"""
Интеграционные тесты для проверки всех компонентов вместе
"""
import pytest
import asyncio
from aioresponses import aioresponses


@pytest.mark.asyncio
async def test_full_image_generation_flow(db, api_client):
    """Тест полного потока генерации изображения"""
    # Создаем пользователя
    user = await db.get_or_create_user(
        user_id=123456,
        username="testuser"
    )

    # Проверяем лимиты
    allowed, msg = await db.check_user_limits(user.id)
    assert allowed is True

    # Создаем запись о генерации
    generation = await db.create_generation(
        user_id=user.id,
        generation_type='image',
        prompt='A beautiful sunset'
    )

    assert generation.status == 'pending'

    # Мокируем API запрос
    with aioresponses() as m:
        m.post(
            api_client.IMAGE_ENDPOINT,
            payload={'url': 'https://example.com/image.png'},
            status=200
        )

        # Генерируем изображение
        result = await api_client.generate_image(
            prompt=generation.prompt
        )

    # Обновляем статус
    await db.update_generation(
        generation.id,
        status='completed',
        file_path='/path/to/image.png'
    )

    # Проверяем что все обновилось
    updated_gen = await db.get_generation(generation.id)
    assert updated_gen.status == 'completed'

    updated_user = await db.get_user(user.id)
    assert updated_user.total_generations == 1


@pytest.mark.asyncio
async def test_full_video_generation_flow(db, api_client):
    """Тест полного потока генерации видео"""
    user = await db.get_or_create_user(user_id=123456)

    generation = await db.create_generation(
        user_id=user.id,
        generation_type='video',
        prompt='Ocean waves'
    )

    with aioresponses() as m:
        # Запуск генерации
        m.post(
            api_client.VIDEO_TEXT_ENDPOINT,
            payload={'success': True, 'video_id': 'video_123'},
            status=200
        )

        # Проверка статуса (queued -> processing -> completed)
        m.get(
            f"{api_client.VIDEO_STATUS_ENDPOINT}?video_id=video_123",
            payload={'status': 'queued'},
            status=200
        )
        m.get(
            f"{api_client.VIDEO_STATUS_ENDPOINT}?video_id=video_123",
            payload={'status': 'processing'},
            status=200
        )
        m.get(
            f"{api_client.VIDEO_STATUS_ENDPOINT}?video_id=video_123",
            payload={
                'status': 'completed',
                'video_url': 'https://example.com/video.mp4'
            },
            status=200
        )

        # Запускаем генерацию
        video_result = await api_client.generate_video_from_text(
            prompt=generation.prompt
        )

        await db.update_generation(
            generation.id,
            api_job_id=video_result['video_id']
        )

        # Ждем завершения
        final_result = await api_client.wait_for_video(
            video_result['video_id'],
            check_interval=0.1,
            max_wait=10
        )

    # Обновляем БД
    await db.update_generation(
        generation.id,
        status='completed',
        file_path='/path/to/video.mp4'
    )

    # Проверяем
    updated_gen = await db.get_generation(generation.id)
    assert updated_gen.status == 'completed'


@pytest.mark.asyncio
async def test_user_limit_enforcement(db):
    """Тест соблюдения лимитов пользователя"""
    user = await db.get_or_create_user(
        user_id=123456,
        daily_limit=2,
        hourly_limit=1
    )

    # Первая генерация - OK
    allowed, _ = await db.check_user_limits(user.id)
    assert allowed is True

    gen1 = await db.create_generation(user.id, 'image', 'Test 1')
    await db.update_generation(gen1.id, status='completed')

    # Вторая генерация - превышает часовой лимит
    allowed, msg = await db.check_user_limits(user.id)
    assert allowed is False
    assert "часовой лимит" in msg.lower()


@pytest.mark.asyncio
async def test_message_history_preservation(db):
    """Тест сохранения истории сообщений"""
    user = await db.get_or_create_user(user_id=123456)

    # Симулируем диалог
    await db.add_message(user.id, 'user', 'Generate sunset image')
    await db.add_message(user.id, 'assistant', 'Image generated')
    await db.add_message(user.id, 'user', 'Generate ocean video')
    await db.add_message(user.id, 'assistant', 'Video generated')

    # Получаем историю
    messages = await db.get_user_messages(user.id)

    assert len(messages) == 4
    assert messages[0].role == 'user'
    assert messages[1].role == 'assistant'


@pytest.mark.asyncio
async def test_concurrent_generations(db, api_client, request_queue):
    """Тест одновременных генераций от разных пользователей"""
    # Создаем трех пользователей
    users = []
    for i in range(3):
        user = await db.get_or_create_user(user_id=100 + i)
        users.append(user)

    with aioresponses() as m:
        # Мокируем API для всех запросов
        for i in range(3):
            m.post(
                api_client.IMAGE_ENDPOINT,
                payload={'url': f'https://example.com/image_{i}.png'},
                status=200
            )

        # Запускаем генерации параллельно
        async def generate_for_user(user, prompt):
            gen = await db.create_generation(user.id, 'image', prompt)
            result = await request_queue.enqueue(
                api_client.generate_image,
                prompt=prompt
            )
            await db.update_generation(gen.id, status='completed')
            return result

        tasks = [
            generate_for_user(users[0], 'Sunset'),
            generate_for_user(users[1], 'Ocean'),
            generate_for_user(users[2], 'Mountains')
        ]

        results = await asyncio.gather(*tasks)

    # Проверяем что все завершились успешно
    assert len(results) == 3
    for user in users:
        updated_user = await db.get_user(user.id)
        assert updated_user.total_generations == 1
