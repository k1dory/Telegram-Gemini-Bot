# Nano Banana Bot

Telegram бот для генерации изображений и видео с помощью Nano Banana Pro API.

## Возможности

- 🖼 **Генерация изображений из текста** - создавайте изображения по текстовым описаниям
- 🎬 **Генерация видео из текста** - создавайте видео по описанию сцены
- 📊 **Статистика** - отслеживайте свои генерации
- 📜 **История** - просматривайте историю всех генераций
- ⚙️ **Админ-панель** - управление пользователями и лимитами
- 🔒 **Проверка подписки** - обязательная подписка на канал
- 🚦 **Rate Limiting** - защита от перегрузки API

## Требования

- Python 3.10+
- Telegram Bot Token (получить у [@BotFather](https://t.me/BotFather))
- Nano Banana API Key (получить на [nanobnanapro.com](https://nanobnanapro.com))
- Канал для проверки подписки

## Установка

### 1. Клонирование репозитория

```bash
git clone <your-repo-url>
cd nanobanan_bot
```

### 2. Создание виртуального окружения

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 3. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 4. Настройка переменных окружения

Создайте файл `.env` на основе `.env.example`:

```bash
cp .env.example .env
```

Отредактируйте `.env` и заполните все необходимые данные:

```env
# Telegram Bot Token (получить у @BotFather)
BOT_TOKEN=your_bot_token_here

# Nano Banana API Key
NANOBANAN_API_KEY=your_api_key_here

# ID канала для проверки подписки
# Чтобы получить ID канала:
# 1. Добавьте бота в канал как администратора
# 2. Используйте @userinfobot или @getidsbot
REQUIRED_CHANNEL_ID=-1001234567890

# ID администраторов (через запятую)
# Чтобы получить свой ID, напишите @userinfobot
ADMIN_IDS=123456789,987654321

# База данных (по умолчанию SQLite)
DATABASE_PATH=./database.db

# Путь для сохранения медиа
MEDIA_PATH=./media

# Лимиты (0 = без лимитов)
DEFAULT_DAILY_LIMIT=0
DEFAULT_HOURLY_LIMIT=0

# Rate limiting для API (запросов в минуту)
API_RATE_LIMIT=10
```

### 5. Создание директории для медиа

```bash
mkdir media
```

## Запуск бота

```bash
python -m bot.main
```

Или создайте файл `run.py` в корне проекта:

```python
from bot.main import main
import asyncio

if __name__ == '__main__':
    asyncio.run(main())
```

И запускайте через:

```bash
python run.py
```

## Структура проекта

```
nanobanan_bot/
├── bot/
│   ├── handlers/          # Обработчики команд и callbacks
│   │   ├── start.py       # /start, /help, статистика
│   │   ├── generate.py    # Генерация изображений/видео
│   │   └── admin.py       # Админ-панель
│   ├── middlewares/       # Middleware
│   │   └── subscription.py # Проверка подписки
│   ├── keyboards/         # Клавиатуры
│   │   └── inline.py      # Inline кнопки
│   ├── utils/             # Утилиты
│   │   └── rate_limiter.py # Rate limiting и очередь
│   ├── config.py          # Конфигурация
│   └── main.py            # Точка входа
├── database/
│   ├── models.py          # Модели SQLAlchemy
│   └── database.py        # Класс для работы с БД
├── api/
│   └── nanobanan.py       # API клиент для Nano Banana
├── media/                 # Сгенерированные файлы
├── requirements.txt       # Зависимости
├── .env.example           # Пример конфигурации
└── README.md
```

## Использование

### Для пользователей

1. Запустите бота командой `/start`
2. Подпишитесь на требуемый канал
3. Выберите тип генерации в меню:
   - **Генерация изображения** - отправьте текстовое описание
4. Дождитесь результата

### Для администраторов

Используйте команду `/admin` для доступа к панели администратора:

- 📊 **Статистика бота** - общая статистика использования
- 👥 **Список пользователей** - все пользователи бота
- ⚙️ **Управление лимитами** - установка лимитов для пользователей
- 🚫 **Банлист** - управление заблокированными пользователями

#### Команды администратора:

```
/admin - Открыть админ-панель
/setlimits - Установить лимиты для пользователя
/ban [user_id] - Заблокировать пользователя
/unban [user_id] - Разблокировать пользователя
```

## Настройка лимитов

Лимиты устанавливаются для каждого пользователя отдельно:

- **Дневной лимит** - количество генераций в день
- **Часовой лимит** - количество генераций в час
- **0** - без лимитов

Пример:
```
/setlimits
123456789
10 5
```

Это установит для пользователя 123456789 лимит в 10 генераций в день и 5 в час.

## API Endpoints

### Nano Banana Image Generation

- **Endpoint**: `POST https://gateway.bananapro.site/api/v1/images/generate`
- **Параметры**:
  - `model`: nano-banana-pro
  - `prompt`: текстовое описание
  - `resolution`: 1K, 2K, 4K
  - `aspect_ratio`: 1:1, 16:9, 9:16, и т.д.

### Nano Banana Video Generation

- **Text-to-Video**: `POST https://nanobananavideo.com/api/v1/text-to-video.php`
- **Image-to-Video**: `POST https://nanobananavideo.com/api/v1/image-to-video.php`
- **Video Status**: `GET https://nanobananavideo.com/api/v1/video-status.php`

## Rate Limiting

Бот использует систему очередей с rate limiting для защиты от перегрузки API:

- Максимум запросов в минуту: настраивается в `API_RATE_LIMIT`
- Максимум одновременных задач: 3
- Автоматическое управление очередью запросов

## База данных

Бот использует SQLite с SQLAlchemy (async). Таблицы:

- **users** - информация о пользователях и их лимитах
- **messages** - история переписки
- **generations** - история генераций (изображения и видео)

## Логирование

Логи сохраняются в файл `bot.log` и выводятся в консоль.

## Тестирование

### Запуск тестов

Все тесты работают **БЕЗ реальных токенов** используя моки и in-memory базу данных:

```bash
# Быстрый запуск всех тестов
python run_tests.py

# С проверкой покрытия кода
python run_tests.py --coverage

# Вручную через pytest
pip install -r requirements-dev.txt
pytest tests/ -v
```

### Что тестируется

- ✅ Database (CRUD операции, лимиты, статистика)
- ✅ API Client (генерация изображений/видео, с моками)
- ✅ Rate Limiter (очередь, token bucket)
- ✅ Config (парсинг настроек)
- ✅ Integration (полные flow генераций)

Подробнее см. [TESTING.md](TESTING.md)

## Code Review

Проект прошел code review, найденные проблемы:

### ✅ Исправлено
- ✅ Утечка bot token в URL
- ✅ Отсутствие таймаутов для download
- ✅ Порядок middleware
- ✅ Отсутствие media директории
- ✅ Индексы в БД
- ✅ **Блокировка очереди** (background tasks)

### 💡 Особенности
- ⚡ **Фоновая генерация**: Видео генерируется в фоне, не блокирует бота
- 🔔 **Уведомления**: Пользователь получает сообщение когда видео готово

Полный отчет: [REVIEW.md](REVIEW.md)

## Troubleshooting

### Ошибка подключения к API

Проверьте правильность API ключа в `.env` файле.

### Не работает проверка подписки

1. Убедитесь, что бот добавлен в канал как администратор
2. Проверьте правильность `REQUIRED_CHANNEL_ID` (должен быть отрицательным числом)
3. ID канала можно получить через @userinfobot или @getidsbot

### Ошибки с базой данных

Удалите файл `database.db` и перезапустите бота - таблицы создадутся автоматически.

### Тесты не проходят

```bash
# Установите dev зависимости
pip install -r requirements-dev.txt

# Запустите с подробным выводом
pytest tests/ -vv --tb=long
```

## Лицензия

MIT

## Поддержка

При возникновении проблем создайте Issue в репозитории.

---

**Источники:**
- [Nano Banana Video API Documentation](https://nanobananavideo.com/documentation.php)
- [Nano Banana Pro API](https://api.bananapro.site/api-docs)
