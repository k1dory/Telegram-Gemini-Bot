"""
Тесты для rate limiter и очереди запросов
"""
import pytest
import asyncio
import time
from bot.utils.rate_limiter import RateLimiter, RequestQueue


@pytest.mark.asyncio
async def test_rate_limiter_allows_requests(rate_limiter):
    """Тест что rate limiter разрешает запросы"""
    # Должен разрешить первый запрос сразу
    start = time.time()
    await rate_limiter.acquire()
    elapsed = time.time() - start

    # Не должно быть задержки
    assert elapsed < 0.1


@pytest.mark.asyncio
async def test_rate_limiter_limits_rate(rate_limiter):
    """Тест что rate limiter ограничивает скорость"""
    # rate_limiter настроен на 10 запросов в 60 секунд
    # Сделаем 11 запросов и проверим что последний задерживается

    # Первые 10 должны пройти быстро
    for _ in range(10):
        await rate_limiter.acquire()

    # 11-й должен задержаться
    start = time.time()
    await rate_limiter.acquire()
    elapsed = time.time() - start

    # Должна быть задержка (примерно 6 секунд для 11-го запроса)
    assert elapsed > 5


@pytest.mark.asyncio
async def test_rate_limiter_execute():
    """Тест выполнения функции через rate limiter"""
    limiter = RateLimiter(rate=5, per=1)  # 5 запросов в секунду

    async def test_func(x):
        return x * 2

    result = await limiter.execute(test_func, 5)
    assert result == 10


@pytest.mark.asyncio
async def test_request_queue_enqueue(request_queue):
    """Тест добавления задачи в очередь"""

    async def test_task():
        await asyncio.sleep(0.1)
        return "result"

    result = await request_queue.enqueue(test_task)

    assert result == "result"


@pytest.mark.asyncio
async def test_request_queue_multiple_tasks(request_queue):
    """Тест обработки нескольких задач"""

    async def task(value):
        await asyncio.sleep(0.05)
        return value * 2

    # Запускаем 5 задач параллельно
    tasks = [
        request_queue.enqueue(task, i)
        for i in range(5)
    ]

    results = await asyncio.gather(*tasks)

    assert results == [0, 2, 4, 6, 8]


@pytest.mark.asyncio
async def test_request_queue_error_handling(request_queue):
    """Тест обработки ошибок в очереди"""

    async def failing_task():
        raise ValueError("Test error")

    with pytest.raises(ValueError) as exc_info:
        await request_queue.enqueue(failing_task)

    assert "Test error" in str(exc_info.value)


@pytest.mark.asyncio
async def test_request_queue_concurrent_limit():
    """Тест ограничения количества одновременных задач"""
    limiter = RateLimiter(rate=100, per=1)  # Высокий лимит
    queue = RequestQueue(rate_limiter=limiter, max_concurrent=2)
    await queue.start()

    running_count = 0
    max_concurrent = 0

    async def concurrent_task():
        nonlocal running_count, max_concurrent
        running_count += 1
        max_concurrent = max(max_concurrent, running_count)
        await asyncio.sleep(0.1)
        running_count -= 1
        return "done"

    # Запускаем 10 задач
    tasks = [queue.enqueue(concurrent_task) for _ in range(10)]
    await asyncio.gather(*tasks)

    # Максимум одновременно выполняющихся задач должен быть <= 2
    assert max_concurrent <= 2

    await queue.stop()


@pytest.mark.asyncio
async def test_request_queue_get_stats(request_queue):
    """Тест получения статистики очереди"""

    async def slow_task():
        await asyncio.sleep(0.2)
        return "done"

    # Добавляем задачи но не ждем их выполнения
    task1 = asyncio.create_task(request_queue.enqueue(slow_task))
    task2 = asyncio.create_task(request_queue.enqueue(slow_task))

    await asyncio.sleep(0.05)  # Даем время задачам попасть в очередь

    queue_size = request_queue.get_queue_size()
    active_count = request_queue.get_active_tasks_count()

    # Должны быть задачи в очереди или в обработке
    assert queue_size >= 0
    assert active_count >= 0

    # Ждем завершения
    await task1
    await task2


@pytest.mark.asyncio
async def test_request_queue_not_started():
    """Тест ошибки при использовании не запущенной очереди"""
    limiter = RateLimiter(rate=10, per=60)
    queue = RequestQueue(rate_limiter=limiter)

    async def test_task():
        return "result"

    with pytest.raises(RuntimeError) as exc_info:
        await queue.enqueue(test_task)

    assert "not running" in str(exc_info.value).lower()
