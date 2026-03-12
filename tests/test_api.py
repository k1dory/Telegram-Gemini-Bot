"""
Тесты для API клиента Nano Banana
"""
import pytest
from aioresponses import aioresponses
from api.nanobanan import NanoBananAPI, NanoBananAPIError


@pytest.mark.asyncio
async def test_generate_image_success(api_client):
    """Тест успешной генерации изображения"""
    with aioresponses() as m:
        m.post(
            NanoBananAPI.IMAGE_ENDPOINT,
            payload={
                'url': 'https://example.com/image.png',
                'status': 'success'
            },
            status=200
        )

        result = await api_client.generate_image(
            prompt="A beautiful sunset",
            resolution="2K"
        )

        assert 'url' in result
        assert result['url'] == 'https://example.com/image.png'


@pytest.mark.asyncio
async def test_generate_image_error(api_client):
    """Тест ошибки при генерации изображения"""
    with aioresponses() as m:
        m.post(
            NanoBananAPI.IMAGE_ENDPOINT,
            payload={'error': 'Invalid API key'},
            status=401
        )

        with pytest.raises(NanoBananAPIError) as exc_info:
            await api_client.generate_image(prompt="Test")

        assert "Invalid API key" in str(exc_info.value)


@pytest.mark.asyncio
async def test_generate_video_from_text_success(api_client):
    """Тест успешной генерации видео из текста"""
    with aioresponses() as m:
        m.post(
            NanoBananAPI.VIDEO_TEXT_ENDPOINT,
            payload={
                'success': True,
                'video_id': 'video_123'
            },
            status=200
        )

        result = await api_client.generate_video_from_text(
            prompt="A camera flying over ocean",
            resolution="720p",
            duration=5
        )

        assert result['success'] is True
        assert result['video_id'] == 'video_123'


@pytest.mark.asyncio
async def test_generate_video_prompt_too_long(api_client):
    """Тест ошибки при слишком длинном промпте"""
    long_prompt = "x" * 501

    with pytest.raises(NanoBananAPIError) as exc_info:
        await api_client.generate_video_from_text(prompt=long_prompt)

    assert "500 символов" in str(exc_info.value)


@pytest.mark.asyncio
async def test_generate_video_invalid_duration(api_client):
    """Тест ошибки при неверной длительности"""
    with pytest.raises(NanoBananAPIError) as exc_info:
        await api_client.generate_video_from_text(
            prompt="Test",
            duration=15  # Максимум 12
        )

    assert "3 до 12" in str(exc_info.value)


@pytest.mark.asyncio
async def test_generate_video_rate_limit(api_client):
    """Тест обработки rate limit"""
    with aioresponses() as m:
        m.post(
            NanoBananAPI.VIDEO_TEXT_ENDPOINT,
            payload={'error': 'Rate limit exceeded'},
            status=429
        )

        with pytest.raises(NanoBananAPIError) as exc_info:
            await api_client.generate_video_from_text(prompt="Test")

        assert "лимит" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_get_video_status_success(api_client):
    """Тест проверки статуса видео"""
    with aioresponses() as m:
        m.get(
            f"{NanoBananAPI.VIDEO_STATUS_ENDPOINT}?video_id=video_123",
            payload={
                'status': 'completed',
                'video_url': 'https://example.com/video.mp4'
            },
            status=200
        )

        result = await api_client.get_video_status('video_123')

        assert result['status'] == 'completed'
        assert 'video_url' in result


@pytest.mark.asyncio
async def test_wait_for_video_completed(api_client):
    """Тест ожидания завершения генерации видео"""
    with aioresponses() as m:
        # Первые два запроса - processing
        m.get(
            f"{NanoBananAPI.VIDEO_STATUS_ENDPOINT}?video_id=video_123",
            payload={'status': 'processing'},
            status=200
        )
        m.get(
            f"{NanoBananAPI.VIDEO_STATUS_ENDPOINT}?video_id=video_123",
            payload={'status': 'processing'},
            status=200
        )
        # Третий - completed
        m.get(
            f"{NanoBananAPI.VIDEO_STATUS_ENDPOINT}?video_id=video_123",
            payload={
                'status': 'completed',
                'video_url': 'https://example.com/video.mp4'
            },
            status=200
        )

        result = await api_client.wait_for_video(
            'video_123',
            check_interval=0.1,
            max_wait=10
        )

        assert result['status'] == 'completed'


@pytest.mark.asyncio
async def test_wait_for_video_failed(api_client):
    """Тест обработки неудачной генерации видео"""
    with aioresponses() as m:
        m.get(
            f"{NanoBananAPI.VIDEO_STATUS_ENDPOINT}?video_id=video_123",
            payload={
                'status': 'failed',
                'error': 'Generation failed'
            },
            status=200
        )

        with pytest.raises(NanoBananAPIError) as exc_info:
            await api_client.wait_for_video('video_123')

        assert "Generation failed" in str(exc_info.value)


@pytest.mark.asyncio
async def test_generate_video_from_image_success(api_client):
    """Тест генерации видео из изображения"""
    with aioresponses() as m:
        m.post(
            NanoBananAPI.VIDEO_IMAGE_ENDPOINT,
            payload={
                'success': True,
                'video_id': 'video_456'
            },
            status=200
        )

        result = await api_client.generate_video_from_image(
            image_url="https://example.com/image.png",
            prompt="Zoom in slowly"
        )

        assert result['success'] is True
        assert result['video_id'] == 'video_456'


@pytest.mark.asyncio
async def test_api_session_reuse(api_client):
    """Тест переиспользования сессии"""
    session1 = await api_client._get_session()
    session2 = await api_client._get_session()

    assert session1 is session2

    await api_client.close()


@pytest.mark.asyncio
async def test_api_close(api_client):
    """Тест закрытия сессии"""
    session = await api_client._get_session()
    assert not session.closed

    await api_client.close()
    assert session.closed
