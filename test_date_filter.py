#!/usr/bin/env python3
"""
Тест фильтра по дате - проверка что query строится правильно
"""

from ted_parser import TEDParser
from datetime import datetime, timedelta

# Создаем конфиг для теста
config = {
    "filters": {
        "query": {"value": ""},
        "countries": {"value": []},
        "cpv_codes": {"value": []},
        "keywords": {"value": ""},
        "exclude_keywords": {"value": ""},
        "min_value": {"value": 0},
        "max_value": {"value": 0},
        "fields": {
            "value": "publication-number,notice-title,publication-date"
        },
        "date_from": {"value": ""},  # Пустая дата - должен использоваться автофильтр
        "date_to": {"value": ""}
    },
    "api": {
        "base_url": "https://api.ted.europa.eu/v3",
        "timeout": 30,
        "max_retries": 3
    }
}

print("=" * 70)
print("ТЕСТ ФИЛЬТРА ПО ДАТЕ")
print("=" * 70)
print()

# Создаем парсер
parser = TEDParser(config_dict=config)

# Строим query
query = parser.build_query()

# Ожидаемая дата (6 месяцев назад)
six_months_ago = (datetime.now() - timedelta(days=180)).strftime('%Y%m%d')
expected_query = f"PD>={six_months_ago}"

print(f"Ожидаемый query: {expected_query}")
print(f"Полученный query: {query}")
print()

if expected_query in query:
    print("✅ ТЕСТ ПРОЙДЕН: Фильтр по дате применяется правильно!")
else:
    print("❌ ТЕСТ НЕ ПРОЙДЕН: Фильтр по дате НЕ применяется!")

print()
print(f"Дата 6 месяцев назад: {six_months_ago}")
print(f"Это означает: {datetime.strptime(six_months_ago, '%Y%m%d').strftime('%d.%m.%Y')}")
print()
print("=" * 70)
