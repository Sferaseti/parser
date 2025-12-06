#!/usr/bin/env python3
"""
Прямой тест TED API - проверка что API вообще возвращает результаты
"""

import requests
import json
from datetime import datetime, timedelta

# Прямой запрос к TED API v3
url = "https://api.ted.europa.eu/v3/notices/search"

# Тест 1: Поиск за последние 6 месяцев БЕЗ ФИЛЬТРОВ
print("=" * 70)
print("ТЕСТ 1: Поиск за последние 6 месяцев БЕЗ ФИЛЬТРОВ")
print("=" * 70)

six_months_ago = (datetime.now() - timedelta(days=180)).strftime('%Y%m%d')
query_1 = f"PD>={six_months_ago}"

payload_1 = {
    "query": query_1,
    "fields": ["publication-number", "notice-title", "publication-date"],
    "page": 1,
    "limit": 5,
    "sort": ["-PD"]
}

print(f"Query: {query_1}")
print()

response = requests.post(url, json=payload_1, headers={"Content-Type": "application/json"})

if response.status_code == 200:
    data = response.json()
    total = len(data.get('notices', []))
    print(f"✅ Статус: {response.status_code}")
    print(f"✅ Найдено: {total} тендеров")

    if total > 0:
        print("\nПервый тендер:")
        print(f"  ID: {data['notices'][0].get('publication-number', 'N/A')}")
        print(f"  Date: {data['notices'][0].get('publication-date', 'N/A')}")
else:
    print(f"❌ Ошибка: {response.status_code}")
    print(response.text[:500])

print()
print()

# Тест 2: Поиск за последние 30 дней БЕЗ ФИЛЬТРОВ
print("=" * 70)
print("ТЕСТ 2: Поиск за последние 30 дней БЕЗ ФИЛЬТРОВ")
print("=" * 70)

thirty_days_ago = (datetime.now() - timedelta(days=30)).strftime('%Y%m%d')
query_2 = f"PD>={thirty_days_ago}"

payload_2 = {
    "query": query_2,
    "fields": ["publication-number", "notice-title", "publication-date"],
    "page": 1,
    "limit": 5,
    "sort": ["-PD"]
}

print(f"Query: {query_2}")
print()

response = requests.post(url, json=payload_2, headers={"Content-Type": "application/json"})

if response.status_code == 200:
    data = response.json()
    total = len(data.get('notices', []))
    print(f"✅ Статус: {response.status_code}")
    print(f"✅ Найдено: {total} тендеров")

    if total > 0:
        print("\nПервый тендер:")
        print(f"  ID: {data['notices'][0].get('publication-number', 'N/A')}")
        print(f"  Date: {data['notices'][0].get('publication-date', 'N/A')}")
else:
    print(f"❌ Ошибка: {response.status_code}")
    print(response.text[:500])

print()
print()

# Тест 3: Поиск с Construction work за 6 месяцев
print("=" * 70)
print("ТЕСТ 3: Поиск Construction work (45000000) за 6 месяцев")
print("=" * 70)

query_3 = f"classification-cpv=45000000 AND PD>={six_months_ago}"

payload_3 = {
    "query": query_3,
    "fields": ["publication-number", "notice-title", "publication-date"],
    "page": 1,
    "limit": 5,
    "sort": ["-PD"]
}

print(f"Query: {query_3}")
print()

response = requests.post(url, json=payload_3, headers={"Content-Type": "application/json"})

if response.status_code == 200:
    data = response.json()
    total = len(data.get('notices', []))
    print(f"✅ Статус: {response.status_code}")
    print(f"✅ Найдено: {total} тендеров")

    if total > 0:
        print("\nПервые тендеры:")
        for i, notice in enumerate(data['notices'][:3], 1):
            print(f"\n  {i}. ID: {notice.get('publication-number', 'N/A')}")
            print(f"     Date: {notice.get('publication-date', 'N/A')}")
else:
    print(f"❌ Ошибка: {response.status_code}")
    print(response.text[:500])

print()
print("=" * 70)
