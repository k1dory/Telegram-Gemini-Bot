import aiohttp
import asyncio
from typing import Optional, Dict, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class NanoBananAPIError(Exception):
    """Исключение для ошибок API"""
    pass


class NanoBananAPI:
    """Клиент для работы с Nano Banana Pro API"""

    # Endpoints
    IMAGE_ENDPOINT = "https://gateway.bananapro.site/api/v1/images/generate"
    VIDEO_TEXT_ENDPOINT = "https://nanobananavideo.com/api/v1/text-to-video.php"
    VIDEO_IMAGE_ENDPOINT = "https://nanobananavideo.com/api/v1/image-to-video.php"
    VIDEO_STATUS_ENDPOINT = "https://nanobananavideo.com/api/v1/video-status.php"

    def __init__(self, api_key: str, timeout: int = 300):
        """
        Инициализация API клиента

        Args:
            api_key: API ключ
            timeout: Таймаут для запросов в секундах
        """
        self.api_key = api_key
        self.timeout = aiohttp.ClientTimeout(total=timeout)
        self.session: Optional[aiohttp.ClientSession] = None

    async def _get_session(self) -> aiohttp.ClientSession:
        """Получить или создать сессию"""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession(timeout=self.timeout)
        return self.session

    async def close(self):
        """Закрыть сессию"""
        if self.session and not self.session.closed:
            await self.session.close()

    async def generate_image(
        self,
        prompt: str,
        resolution: str = "2K",
        aspect_ratio: str = "1:1",
        model: str = "nano-banana-pro"
    ) -> Dict[str, Any]:
        """
        Генерация изображения из текста

        Args:
            prompt: Текстовое описание
            resolution: Разрешение (1K, 2K, 4K)
            aspect_ratio: Соотношение сторон (1:1, 16:9, 9:16, etc)
            model: Модель для генерации

        Returns:
            Dict с результатом генерации

        Raises:
            NanoBananAPIError: При ошибках API
        """
        session = await self._get_session()

        # Пробуем разные варианты авторизации
        # Вариант 1: X-API-Key заголовок (часто используется в gateway)
        headers = {
            "X-API-Key": self.api_key,
            "Content-Type": "application/json"
        }

        payload = {
            "model": model,
            "prompt": prompt,
            "resolution": resolution,
            "aspect_ratio": aspect_ratio
        }

        logger.info(f"Sending image generation request: {prompt[:50]}...")
        logger.debug(f"API endpoint: {self.IMAGE_ENDPOINT}")
        logger.debug(f"Payload: {payload}")

        try:
            async with session.post(self.IMAGE_ENDPOINT, json=payload, headers=headers) as response:
                data = await response.json()

                if response.status != 200:
                    # Обрабатываем разные форматы ошибок
                    if isinstance(data, dict):
                        if 'error' in data:
                            error_msg = data['error']
                            if isinstance(error_msg, dict):
                                error_msg = error_msg.get('message', str(error_msg))
                        elif 'message' in data:
                            error_msg = data['message']
                        else:
                            error_msg = str(data)
                    else:
                        error_msg = f'HTTP {response.status}'
                    raise NanoBananAPIError(f"Ошибка генерации изображения: {error_msg}")

                return data

        except aiohttp.ClientError as e:
            logger.error(f"Network error during image generation: {e}")
            raise NanoBananAPIError(f"Сетевая ошибка: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error during image generation: {e}")
            raise NanoBananAPIError(f"Неожиданная ошибка: {str(e)}")

    async def generate_video_from_text(
        self,
        prompt: str,
        resolution: str = "720p",
        duration: int = 5,
        aspect_ratio: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Генерация видео из текста

        Args:
            prompt: Текстовое описание (макс 500 символов)
            resolution: Разрешение (480p, 720p, 1080p)
            duration: Длительность в секундах (3-12)
            aspect_ratio: Соотношение сторон (опционально)

        Returns:
            Dict с video_id и статусом

        Raises:
            NanoBananAPIError: При ошибках API
        """
        if len(prompt) > 500:
            raise NanoBananAPIError("Промпт не может быть длиннее 500 символов")

        if duration < 3 or duration > 12:
            raise NanoBananAPIError("Длительность должна быть от 3 до 12 секунд")

        session = await self._get_session()

        headers = {
            "X-API-Key": self.api_key,
            "Content-Type": "application/json"
        }

        payload = {
            "prompt": prompt,
            "resolution": resolution,
            "duration": duration
        }

        if aspect_ratio:
            payload["aspect_ratio"] = aspect_ratio

        try:
            async with session.post(self.VIDEO_TEXT_ENDPOINT, json=payload, headers=headers) as response:
                data = await response.json()

                if response.status == 429:
                    raise NanoBananAPIError("Превышен лимит запросов. Подождите немного.")

                if response.status != 200 or not data.get('success'):
                    error_msg = data.get('error', f'HTTP {response.status}')
                    raise NanoBananAPIError(f"Ошибка генерации видео: {error_msg}")

                return data

        except aiohttp.ClientError as e:
            logger.error(f"Network error during video generation: {e}")
            raise NanoBananAPIError(f"Сетевая ошибка: {str(e)}")
        except NanoBananAPIError:
            raise
        except Exception as e:
            logger.error(f"Unexpected error during video generation: {e}")
            raise NanoBananAPIError(f"Неожиданная ошибка: {str(e)}")

    async def generate_video_from_image(
        self,
        image_url: str,
        prompt: str,
        resolution: str = "720p",
        duration: int = 5
    ) -> Dict[str, Any]:
        """
        Генерация видео из изображения

        Args:
            image_url: URL изображения
            prompt: Текстовое описание
            resolution: Разрешение (480p, 720p, 1080p)
            duration: Длительность в секундах (3-12)

        Returns:
            Dict с video_id и статусом

        Raises:
            NanoBananAPIError: При ошибках API
        """
        session = await self._get_session()

        headers = {
            "X-API-Key": self.api_key,
            "Content-Type": "application/json"
        }

        payload = {
            "image_urls": [image_url],
            "prompt": prompt,
            "resolution": resolution,
            "duration": duration
        }

        try:
            async with session.post(self.VIDEO_IMAGE_ENDPOINT, json=payload, headers=headers) as response:
                data = await response.json()

                if response.status == 429:
                    raise NanoBananAPIError("Превышен лимит запросов. Подождите немного.")

                if response.status != 200 or not data.get('success'):
                    error_msg = data.get('error', f'HTTP {response.status}')
                    raise NanoBananAPIError(f"Ошибка генерации видео: {error_msg}")

                return data

        except aiohttp.ClientError as e:
            logger.error(f"Network error during video from image generation: {e}")
            raise NanoBananAPIError(f"Сетевая ошибка: {str(e)}")
        except NanoBananAPIError:
            raise
        except Exception as e:
            logger.error(f"Unexpected error during video from image generation: {e}")
            raise NanoBananAPIError(f"Неожиданная ошибка: {str(e)}")

    async def get_video_status(self, video_id: str) -> Dict[str, Any]:
        """
        Получить статус генерации видео

        Args:
            video_id: ID видео

        Returns:
            Dict со статусом и URL если готово

        Raises:
            NanoBananAPIError: При ошибках API
        """
        session = await self._get_session()

        headers = {
            "X-API-Key": self.api_key
        }

        try:
            async with session.get(
                f"{self.VIDEO_STATUS_ENDPOINT}?video_id={video_id}",
                headers=headers
            ) as response:
                data = await response.json()

                if response.status != 200:
                    error_msg = data.get('error', f'HTTP {response.status}')
                    raise NanoBananAPIError(f"Ошибка проверки статуса: {error_msg}")

                return data

        except aiohttp.ClientError as e:
            logger.error(f"Network error during status check: {e}")
            raise NanoBananAPIError(f"Сетевая ошибка: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error during status check: {e}")
            raise NanoBananAPIError(f"Неожиданная ошибка: {str(e)}")

    async def wait_for_video(
        self,
        video_id: str,
        check_interval: int = 5,
        max_wait: int = 300
    ) -> Dict[str, Any]:
        """
        Ожидание завершения генерации видео

        Args:
            video_id: ID видео
            check_interval: Интервал проверки в секундах
            max_wait: Максимальное время ожидания в секундах

        Returns:
            Dict с готовым видео

        Raises:
            NanoBananAPIError: При ошибках или таймауте
        """
        start_time = datetime.now()

        while True:
            elapsed = (datetime.now() - start_time).total_seconds()
            if elapsed > max_wait:
                raise NanoBananAPIError("Превышено время ожидания генерации видео")

            status_data = await self.get_video_status(video_id)
            status = status_data.get('status')

            if status == 'completed':
                return status_data
            elif status == 'failed':
                error = status_data.get('error', 'Неизвестная ошибка')
                raise NanoBananAPIError(f"Генерация видео не удалась: {error}")
            elif status in ['queued', 'processing']:
                await asyncio.sleep(check_interval)
            else:
                raise NanoBananAPIError(f"Неизвестный статус: {status}")
