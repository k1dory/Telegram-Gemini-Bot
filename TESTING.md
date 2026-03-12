# Тестирование Nano Banana Bot

## Быстрый старт

### Запуск всех тестов:
```bash
python run_tests.py
```

### С проверкой покрытия кода:
```bash
python run_tests.py --coverage
```

### Вручную через pytest:
```bash
# Установить dev зависимости
pip install -r requirements-dev.txt

# Запустить все тесты
pytest tests/ -v

# Запустить конкретный тест
pytest tests/test_database.py -v

# С покрытием
pytest tests/ --cov=. --cov-report=html
```

## Структура тестов

```
tests/
├── conftest.py              # Pytest фикстуры (db, api_client, queue)
├── test_database.py         # Тесты БД (SQLite in-memory)
├── test_api.py              # Тесты API клиента (mocked)
├── test_rate_limiter.py     # Тесты rate limiter и очереди
├── test_config.py           # Тесты конфигурации
└── test_integration.py      # Интеграционные тесты
```

## Что тестируется

### ✅ Database (test_database.py)
- Создание и обновление пользователей
- Проверка лимитов (hourly/daily)
- Блокировка пользователей
- История сообщений
- Генерации (создание, обновление, статус)
- Статистика

### ✅ API Client (test_api.py)
- Генерация изображений
- Генерация видео (текст → видео)
- Генерация видео (изображение → видео)
- Проверка статуса видео
- Ожидание завершения генерации
- Обработка ошибок и rate limits
- Управление сессиями

### ✅ Rate Limiter (test_rate_limiter.py)
- Token bucket алгоритм
- Очередь запросов
- Ограничение concurrent задач
- Обработка ошибок в очереди
- Статистика очереди

### ✅ Config (test_config.py)
- Парсинг переменных окружения
- Значения по умолчанию
- Преобразование списка админов

### ✅ Integration (test_integration.py)
- Полный flow генерации изображения
- Полный flow генерации видео
- Проверка лимитов
- История переписки
- Concurrent генерации

## Фикстуры

### `db` - In-memory база данных
```python
@pytest.mark.asyncio
async def test_my_function(db):
    user = await db.get_or_create_user(user_id=123)
    assert user.id == 123
```

### `api_client` - API клиент с моками
```python
@pytest.mark.asyncio
async def test_api(api_client):
    with aioresponses() as m:
        m.post(api_client.IMAGE_ENDPOINT, payload={'url': 'test.png'})
        result = await api_client.generate_image(prompt="test")
```

### `request_queue` - Очередь запросов
```python
@pytest.mark.asyncio
async def test_queue(request_queue):
    result = await request_queue.enqueue(my_async_func, arg1, arg2)
```

## Mocking

Используется `aioresponses` для мокирования HTTP запросов:

```python
from aioresponses import aioresponses

@pytest.mark.asyncio
async def test_something(api_client):
    with aioresponses() as m:
        # Мокируем POST запрос
        m.post('https://api.example.com/endpoint',
               payload={'result': 'success'},
               status=200)

        result = await api_client.some_method()
        assert result['result'] == 'success'
```

## Отсутствующие тесты (TODO)

- [ ] Тесты для handlers (требует мокирование aiogram)
- [ ] Тесты для middleware (subscription check)
- [ ] Тесты для keyboards
- [ ] E2E тесты с реальным ботом (staging)

## Известные проблемы

### ⚠️ Slow tests
Некоторые тесты rate_limiter могут быть медленными (5-6 секунд), так как тестируют реальные задержки.

Пропустить медленные тесты:
```bash
pytest tests/ -v -m "not slow"
```

## CI/CD

Для GitHub Actions создайте `.github/workflows/tests.yml`:

```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-python@v2
        with:
          python-version: '3.10'
      - run: pip install -r requirements.txt -r requirements-dev.txt
      - run: pytest tests/ -v --cov=. --cov-report=xml
      - uses: codecov/codecov-action@v2
```

## Покрытие кода

Текущее покрытие (оценка):
- Database: ~95%
- API Client: ~90%
- Rate Limiter: ~85%
- Config: ~100%
- Handlers: 0% (не тестируются пока)

Цель: >80% общего покрытия

## Запуск тестов без установки зависимостей

Используется in-memory SQLite и моки, поэтому:
- ✅ НЕ требуется bot token
- ✅ НЕ требуется API key
- ✅ НЕ требуется канал в Telegram
- ✅ НЕ требуется Redis/PostgreSQL

Все зависимости - только Python пакеты из requirements.txt и requirements-dev.txt!
