#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Скрипт для запуска тестов без реальных токенов
"""
import subprocess
import sys
import os

# Устанавливаем UTF-8 для вывода в консоль (Windows fix)
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')


def run_tests():
    """Запуск всех тестов"""
    print("=" * 60)
    print("Запуск тестов Nano Banana Bot")
    print("=" * 60)

    # Устанавливаем dev зависимости
    print("\nПроверка dev зависимостей...")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", "requirements-dev.txt"])

    # Запускаем тесты
    print("\nЗапуск тестов...\n")
    result = subprocess.run([
        sys.executable, "-m", "pytest",
        "tests/",
        "-v",
        "--tb=short",
        "--color=yes"
    ])

    if result.returncode == 0:
        print("\n" + "=" * 60)
        print("Все тесты прошли успешно!")
        print("=" * 60)
    else:
        print("\n" + "=" * 60)
        print("Некоторые тесты не прошли")
        print("=" * 60)
        sys.exit(1)


def run_tests_with_coverage():
    """Запуск тестов с покрытием"""
    print("=" * 60)
    print("Запуск тестов с проверкой покрытия кода")
    print("=" * 60)

    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", "requirements-dev.txt"])

    result = subprocess.run([
        sys.executable, "-m", "pytest",
        "tests/",
        "-v",
        "--cov=.",
        "--cov-report=term-missing",
        "--cov-report=html",
        "--tb=short"
    ])

    if result.returncode == 0:
        print("\n" + "=" * 60)
        print("Все тесты прошли!")
        print("Отчет о покрытии сохранен в htmlcov/index.html")
        print("=" * 60)
    else:
        sys.exit(1)


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Запуск тестов')
    parser.add_argument('--coverage', action='store_true', help='Запустить с проверкой покрытия кода')

    args = parser.parse_args()

    if args.coverage:
        run_tests_with_coverage()
    else:
        run_tests()
