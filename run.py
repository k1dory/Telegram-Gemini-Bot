#!/usr/bin/env python
"""
Точка входа для запуска Nano Banana Bot
"""
import asyncio
from bot.main import main

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Бот остановлен пользователем")
    except Exception as e:
        print(f"❌ Критическая ошибка: {e}")
        raise
