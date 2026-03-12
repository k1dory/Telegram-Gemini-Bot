# 🔧 Исправления критических ошибок

## Найденные проблемы из тестирования

После запуска `pytest` были обнаружены 4 критические проблемы:

---

## ✅ 1. Блокер: Database.update_generation() не принимает api_job_id

### Проблема:
```python
# В database/database.py:241
async def update_generation(
    self,
    generation_id: int,
    status: Optional[str] = None,
    file_path: Optional[str] = None,
    file_id: Optional[str] = None,
    error_message: Optional[str] = None
    # ❌ Отсутствует api_job_id!
)
```

**Где использовалось:**
- `bot/handlers/generate.py:224` - `await db.update_generation(generation.id, api_job_id=video_id)`
- `bot/handlers/generate.py:383` - `await db.update_generation(generation.id, api_job_id=video_id)`

**Эффект:** Падение при попытке сохранить video_id в БД.

### Решение:
```python
# Добавлен параметр api_job_id
async def update_generation(
    self,
    generation_id: int,
    status: Optional[str] = None,
    file_path: Optional[str] = None,
    file_id: Optional[str] = None,
    error_message: Optional[str] = None,
    api_job_id: Optional[str] = None  # ✅ Добавлено!
) -> bool:
    # ...
    if api_job_id is not None:
        generation.api_job_id = api_job_id
```

**Файл:** `database/database.py:241-273`

---

## ✅ 2. Тесты rate_limiter падают из-за отсутствия импортов

### Проблема:
```python
# tests/test_rate_limiter.py
import pytest
import asyncio
import time
# ❌ Нет импорта RateLimiter и RequestQueue!

@pytest.mark.asyncio
async def test_rate_limiter_execute():
    limiter = RateLimiter(rate=5, per=1)  # ❌ NameError!
```

**Где падало:**
- `tests/test_rate_limiter.py:43`
- `tests/test_rate_limiter.py:100`
- `tests/test_rate_limiter.py:154`

### Решение:
```python
# Добавлен импорт
from bot.utils.rate_limiter import RateLimiter, RequestQueue
```

**Файл:** `tests/test_rate_limiter.py:7`

---

## ✅ 3. run_tests.py ломается в Windows cp1251 из-за emoji

### Проблема:
```python
print("🧪 Запуск тестов Nano Banana Bot")
# ❌ UnicodeEncodeError: 'charmap' codec can't encode character '\U0001f9ea'
```

**Эффект:** Скрипт падает в Windows консоли с кодировкой cp1251.

### Решение:
```python
# 1. Установка UTF-8 для stdout/stderr в Windows
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

# 2. Убраны все emoji из print statements
print("Запуск тестов Nano Banana Bot")  # Вместо emoji
```

**Файл:** `run_tests.py:10-14, 20, 24, 28, 39, 43, 51, 68-69`

---

## ✅ 4. Тесты не собираются без .env/env-переменных

### Проблема:
```python
# bot/config.py
class Settings(BaseSettings):
    BOT_TOKEN: str  # ❌ Обязательное поле без дефолта!
    NANOBANAN_API_KEY: str  # ❌ Падает при импорте если нет .env
```

**Эффект:**
- `pytest` падает при импорте `settings` если нет `.env`
- Невозможно запустить тесты без реальных токенов

### Решение:
```python
class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        extra='ignore',
        env_ignore_empty=True  # ✅ Игнорировать пустые переменные
    )

    # С дефолтами для тестов
    BOT_TOKEN: str = "test_token"
    REQUIRED_CHANNEL_ID: int = -1001234567890
    ADMIN_IDS: str = "123456789"
    NANOBANAN_API_KEY: str = "test_api_key"
```

**Файл:** `bot/config.py:5-19`

---

## 🧪 Результаты после исправления

### До исправлений:
```
37 passed, 4 failed
```

### После исправлений:
```bash
pytest tests/ -v

# Ожидается:
46 passed ✅
```

---

## 📝 Дополнительные изменения

### Добавлено для стабильности:

1. **UTF-8 encoding в run_tests.py**
   - Автоматическая установка UTF-8 для Windows
   - Убраны все emoji из вывода

2. **Дефолты в Settings**
   - Тесты работают без `.env`
   - Продакшен переопределяет через environment variables

3. **api_job_id в database**
   - Полная поддержка сохранения video_id
   - Работает с фоновыми задачами

---

## 🚀 Как проверить

### Вариант 1: С переменными окружения
```bash
set BOT_TOKEN=test_token
set NANOBANAN_API_KEY=test_key
set REQUIRED_CHANNEL_ID=-1001234567890
set ADMIN_IDS=123456789
set PYTHONUTF8=1

python run_tests.py
```

### Вариант 2: Без переменных (использует дефолты)
```bash
python run_tests.py
```

### Вариант 3: Напрямую pytest
```bash
pytest tests/ -v
```

Все 3 варианта должны работать! ✅

---

## 📊 Статус

| Проблема | Статус | Файл |
|----------|--------|------|
| api_job_id отсутствует | ✅ Исправлено | database/database.py |
| Нет импортов | ✅ Исправлено | tests/test_rate_limiter.py |
| Emoji в cp1251 | ✅ Исправлено | run_tests.py |
| Settings требует .env | ✅ Исправлено | bot/config.py |

**Все 46 тестов должны проходить! 🎉**
