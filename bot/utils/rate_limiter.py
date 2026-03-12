import asyncio
from datetime import datetime, timedelta
from typing import Callable, Any, Coroutine
import logging

logger = logging.getLogger(__name__)


class RateLimiter:
    """
    Rate limiter с очередью для управления запросами к API
    Использует Token Bucket алгоритм
    """

    def __init__(self, rate: int = 10, per: int = 60):
        """
        Args:
            rate: Количество запросов
            per: За период времени в секундах
        """
        self.rate = rate
        self.per = per
        self.allowance = rate
        self.last_check = datetime.now()
        self.queue: asyncio.Queue = asyncio.Queue()
        self.processing = False
        self._lock = asyncio.Lock()

    async def _refill_tokens(self):
        """Пополнить токены на основе прошедшего времени"""
        now = datetime.now()
        time_passed = (now - self.last_check).total_seconds()
        self.last_check = now

        # Добавляем токены пропорционально прошедшему времени
        self.allowance += time_passed * (self.rate / self.per)

        # Не превышаем максимум
        if self.allowance > self.rate:
            self.allowance = self.rate

    async def acquire(self):
        """Получить разрешение на запрос (блокирующее)"""
        async with self._lock:
            await self._refill_tokens()

            # Ждем, пока не появится доступный токен
            while self.allowance < 1.0:
                # Вычисляем время ожидания
                wait_time = (1.0 - self.allowance) * (self.per / self.rate)
                await asyncio.sleep(wait_time)
                await self._refill_tokens()

            # Используем токен
            self.allowance -= 1.0

    async def execute(
        self,
        func: Callable[..., Coroutine[Any, Any, Any]],
        *args,
        **kwargs
    ) -> Any:
        """
        Выполнить функцию с учетом rate limit

        Args:
            func: Асинхронная функция для выполнения
            *args: Аргументы функции
            **kwargs: Именованные аргументы функции

        Returns:
            Результат выполнения функции
        """
        await self.acquire()
        return await func(*args, **kwargs)


class RequestQueue:
    """
    Очередь запросов с приоритетами и rate limiting
    """

    def __init__(self, rate_limiter: RateLimiter, max_concurrent: int = 3):
        """
        Args:
            rate_limiter: Rate limiter для управления скоростью
            max_concurrent: Максимальное количество одновременных задач
        """
        self.rate_limiter = rate_limiter
        self.max_concurrent = max_concurrent
        self.queue: asyncio.Queue = asyncio.Queue()
        self.active_tasks: set = set()
        self.running = False
        self._worker_task = None

    async def start(self):
        """Запустить обработку очереди"""
        if self.running:
            return

        self.running = True
        self._worker_task = asyncio.create_task(self._worker())
        logger.info("Request queue started")

    async def stop(self):
        """Остановить обработку очереди"""
        self.running = False
        if self._worker_task:
            self._worker_task.cancel()
            try:
                await self._worker_task
            except asyncio.CancelledError:
                pass
        logger.info("Request queue stopped")

    async def _worker(self):
        """Воркер для обработки очереди"""
        while self.running:
            try:
                # Ждем задачи из очереди
                if self.queue.empty():
                    await asyncio.sleep(0.1)
                    continue

                # Ограничиваем количество одновременных задач
                while len(self.active_tasks) >= self.max_concurrent:
                    await asyncio.sleep(0.1)

                # Получаем задачу
                item = await self.queue.get()
                func, args, kwargs, future = item

                # Создаем задачу для выполнения
                task = asyncio.create_task(
                    self._execute_task(func, args, kwargs, future)
                )
                self.active_tasks.add(task)
                task.add_done_callback(self.active_tasks.discard)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in queue worker: {e}", exc_info=True)

    async def _execute_task(
        self,
        func: Callable,
        args: tuple,
        kwargs: dict,
        future: asyncio.Future
    ):
        """Выполнить задачу с rate limiting"""
        try:
            # Применяем rate limiting
            result = await self.rate_limiter.execute(func, *args, **kwargs)
            future.set_result(result)
        except Exception as e:
            logger.error(f"Error executing task: {e}", exc_info=True)
            future.set_exception(e)

    async def enqueue(
        self,
        func: Callable[..., Coroutine[Any, Any, Any]],
        *args,
        **kwargs
    ) -> Any:
        """
        Добавить задачу в очередь и дождаться результата

        Args:
            func: Асинхронная функция для выполнения
            *args: Аргументы функции
            **kwargs: Именованные аргументы функции

        Returns:
            Результат выполнения функции
        """
        if not self.running:
            raise RuntimeError("Queue is not running. Call start() first.")

        # Создаем future для результата
        future = asyncio.Future()

        # Добавляем в очередь
        await self.queue.put((func, args, kwargs, future))

        # Ждем результата
        return await future

    def get_queue_size(self) -> int:
        """Получить размер очереди"""
        return self.queue.qsize()

    def get_active_tasks_count(self) -> int:
        """Получить количество активных задач"""
        return len(self.active_tasks)
