#!/bin/bash

# Скрипт для быстрой настройки TED Parser

echo "================================"
echo "TED Parser - Установка"
echo "================================"
echo ""

# Проверка Python
if ! command -v python3 &> /dev/null; then
    echo "Ошибка: Python 3 не найден"
    exit 1
fi

echo "✓ Python найден: $(python3 --version)"

# Установка зависимостей
echo ""
echo "Установка зависимостей..."
pip3 install -r requirements.txt

if [ $? -eq 0 ]; then
    echo "✓ Зависимости установлены"
else
    echo "✗ Ошибка при установке зависимостей"
    exit 1
fi

# Создание конфигурационных файлов
echo ""
echo "Настройка конфигурации..."

if [ ! -f "config.json" ]; then
    cp config.example.json config.json
    echo "✓ Создан config.json (настройте его под свои требования)"
else
    echo "⚠ config.json уже существует"
fi

if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "✓ Создан .env (заполните данные для уведомлений)"
else
    echo "⚠ .env уже существует"
fi

# Создание исполняемого файла
chmod +x main.py

echo ""
echo "================================"
echo "Установка завершена!"
echo "================================"
echo ""
echo "Следующие шаги:"
echo "1. Настройте config.json под ваши фильтры"
echo "2. (Опционально) Заполните .env для email/Telegram уведомлений"
echo "3. Запустите тестовую проверку: python3 main.py --once"
echo ""
echo "Команды:"
echo "  python3 main.py --once       - однократная проверка"
echo "  python3 main.py --continuous - непрерывный мониторинг"
echo "  python3 main.py --stats      - статистика"
echo "  python3 main.py --help       - помощь"
echo ""
