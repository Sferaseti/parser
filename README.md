# TED Tender Monitor

Автоматический парсер и монитор тендеров с европейской платформы [TED (Tenders Electronic Daily)](https://ted.europa.eu/).

## Возможности

- Автоматический поиск тендеров по настраиваемым фильтрам через официальный TED API
- Отслеживание новых тендеров и уведомления о них
- Поддержка множественных типов уведомлений: консоль, email, Telegram
- База данных для хранения истории тендеров
- Гибкая система фильтрации по странам, CPV кодам, ключевым словам, стоимости
- Режимы работы: однократная проверка или непрерывный мониторинг

## Установка

### Требования

- Python 3.7+
- pip

### Установка зависимостей

```bash
pip install -r requirements.txt
```

## Настройка

### 1. Создание конфигурационного файла

Скопируйте пример конфигурации:

```bash
cp config.example.json config.json
```

Отредактируйте `config.json` под ваши требования.

### 2. Настройка переменных окружения (опционально)

Для email и Telegram уведомлений создайте файл `.env`:

```bash
cp .env.example .env
```

Заполните необходимые данные в `.env`.

## Использование

### Однократная проверка

Проверить новые тендеры один раз:

```bash
python main.py --once
```

### Непрерывный мониторинг

Запустить автоматический мониторинг с интервалами (настраивается в config.json):

```bash
python main.py --continuous
```

### Просмотр статистики

Показать статистику из базы данных:

```bash
python main.py --stats
```

### Очистка базы данных

Удалить старые обработанные тендеры:

```bash
python main.py --cleanup
```

### Использование другого конфига

```bash
python main.py --config my_config.json --once
```

## Настройка фильтров

### Основные параметры в config.json

#### Query (Expert Query)

Используется синтаксис TED Expert Query:

```json
{
  "filters": {
    "query": {
      "value": "PD=[20240101<>20241231] AND CY=[DE]"
    }
  }
}
```

**Примеры:**

- `PD=[20240101<>20241231]` - дата публикации с 01.01.2024 по 31.12.2024
- `CY=[DE]` - страна Германия
- `PC=[45000000]` - CPV код (строительные работы)
- `TD>=[2024-12-01]` - дедлайн не раньше 01.12.2024

#### Страны (Country Codes)

ISO коды стран:

```json
{
  "countries": {
    "value": ["DE", "FR", "IT"]
  }
}
```

Популярные коды:
- `DE` - Германия
- `FR` - Франция
- `IT` - Италия
- `ES` - Испания
- `PL` - Польша
- `NL` - Нидерланды

#### CPV коды (Common Procurement Vocabulary)

Классификация закупок:

```json
{
  "cpv_codes": {
    "value": ["45000000", "48000000"]
  }
}
```

Популярные CPV коды:
- `45000000` - Строительные работы
- `48000000` - Программное обеспечение
- `50000000` - Услуги по ремонту и обслуживанию
- `71000000` - Архитектурные, инженерные услуги
- `72000000` - IT услуги

Полный справочник: [CPV codes](https://simap.ted.europa.eu/cpv)

#### Ключевые слова

```json
{
  "keywords": {
    "value": ["software", "development"]
  },
  "exclude_keywords": {
    "value": ["military", "defense"]
  }
}
```

#### Стоимость контракта

```json
{
  "min_value": {
    "value": 10000
  },
  "max_value": {
    "value": 1000000
  }
}
```

### Поля данных (Fields)

Какие поля получать из API:

- `ND` - Notice ID (идентификатор)
- `PD` - Publication Date (дата публикации)
- `TI` - Title (название)
- `TY` - Type (тип тендера)
- `CY` - Country (страна)
- `PC` - CPV code
- `TD` - Tender Deadline (дедлайн)
- `OC` - Original Currency (валюта)
- `NC` - Notice Currency
- `AA` - Awarding Authority (заказчик)
- `CONTENT` - Полное содержание

## Уведомления

### Консоль (по умолчанию)

```json
{
  "notifications": {
    "enabled": true,
    "type": "console"
  }
}
```

### Email

1. Настройте параметры в `.env`:

```env
EMAIL_FROM=your-email@gmail.com
EMAIL_TO=recipient@example.com
EMAIL_PASSWORD=your-app-password
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
```

2. Включите в `config.json`:

```json
{
  "notifications": {
    "enabled": true,
    "type": "email",
    "email": {
      "enabled": true
    }
  }
}
```

**Примечание для Gmail:**
- Используйте [App Password](https://support.google.com/accounts/answer/185833)
- Включите двухфакторную аутентификацию

### Telegram

1. Создайте бота через [@BotFather](https://t.me/botfather)
2. Получите Chat ID через [@userinfobot](https://t.me/userinfobot)
3. Настройте `.env`:

```env
TELEGRAM_BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrsTUVwxyz
TELEGRAM_CHAT_ID=123456789
```

4. Включите в `config.json`:

```json
{
  "notifications": {
    "enabled": true,
    "type": "telegram",
    "telegram": {
      "enabled": true
    }
  }
}
```

### Все типы уведомлений

```json
{
  "notifications": {
    "enabled": true,
    "type": "all"
  }
}
```

## Расписание проверок

Настройка автоматических проверок:

```json
{
  "schedule": {
    "enabled": true,
    "interval_minutes": 60,
    "check_on_startup": true
  }
}
```

- `interval_minutes` - интервал между проверками в минутах
- `check_on_startup` - запускать проверку сразу при старте

## Примеры конфигураций

### Пример 1: Тендеры на IT услуги в Германии

```json
{
  "filters": {
    "query": {
      "value": ""
    },
    "countries": {
      "value": ["DE"]
    },
    "cpv_codes": {
      "value": ["48000000", "72000000"]
    },
    "keywords": {
      "value": ["software", "development"]
    },
    "min_value": {
      "value": 50000
    }
  }
}
```

### Пример 2: Строительные тендеры в Европе

```json
{
  "filters": {
    "query": {
      "value": "PD>=[20240101]"
    },
    "countries": {
      "value": ["DE", "FR", "IT", "ES"]
    },
    "cpv_codes": {
      "value": ["45000000"]
    },
    "min_value": {
      "value": 100000
    },
    "max_value": {
      "value": 5000000
    }
  }
}
```

## Структура проекта

```
parser/
├── main.py              # Главный файл запуска
├── ted_parser.py        # Модуль для работы с TED API
├── database.py          # Работа с базой данных
├── notifications.py     # Система уведомлений
├── config.json          # Конфигурация (создается из примера)
├── config.example.json  # Пример конфигурации
├── .env                 # Переменные окружения (создается из примера)
├── .env.example         # Пример переменных окружения
├── requirements.txt     # Зависимости Python
├── tenders.db          # База данных SQLite (создается автоматически)
├── ted_parser.log      # Лог файл
└── README.md           # Документация
```

## Запуск как сервис (Linux)

Создайте systemd service файл `/etc/systemd/system/ted-monitor.service`:

```ini
[Unit]
Description=TED Tender Monitor
After=network.target

[Service]
Type=simple
User=your-user
WorkingDirectory=/path/to/parser
ExecStart=/usr/bin/python3 /path/to/parser/main.py --continuous
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Запустите сервис:

```bash
sudo systemctl enable ted-monitor
sudo systemctl start ted-monitor
sudo systemctl status ted-monitor
```

## Запуск через cron

Добавьте в crontab для проверки каждый час:

```bash
crontab -e
```

```cron
0 * * * * cd /path/to/parser && /usr/bin/python3 main.py --once >> /var/log/ted-monitor.log 2>&1
```

## Troubleshooting

### Ошибка при подключении к API

- Проверьте доступ к интернету
- Убедитесь, что ted.europa.eu доступен
- Проверьте firewall и прокси настройки

### Нет новых тендеров

- Проверьте правильность фильтров в config.json
- Попробуйте расширить критерии поиска
- Проверьте логи в `ted_parser.log`

### Email не отправляются

- Проверьте правильность данных в `.env`
- Для Gmail используйте App Password
- Проверьте SMTP настройки для вашего провайдера

### Telegram не работает

- Убедитесь, что бот создан через @BotFather
- Проверьте правильность токена и Chat ID
- Отправьте боту `/start` для активации

## API Reference

### TED API Documentation

- [Официальная документация](https://docs.ted.europa.eu/)
- [Search API](https://docs.ted.europa.eu/ODS/latest/reuse/search-api.html)
- [Expert Query Syntax](https://ted.europa.eu/api/documentation/index.html)

### Полезные ссылки

- [TED Website](https://ted.europa.eu/)
- [CPV Codes](https://simap.ted.europa.eu/cpv)
- [Country Codes](https://en.wikipedia.org/wiki/ISO_3166-1_alpha-2)

## Лицензия

MIT License

## Автор

Проект создан для автоматического мониторинга европейских тендеров.

## Поддержка

При возникновении проблем:
1. Проверьте логи в `ted_parser.log`
2. Убедитесь, что все зависимости установлены
3. Проверьте правильность конфигурации
