#!/usr/bin/env python3
"""
Тест поиска с указанием дат
"""

import requests
import json
from datetime import datetime, timedelta

# URL локального сервера
BASE_URL = "http://localhost:8001"

# Логин
login_response = requests.post(
    f"{BASE_URL}/api/auth/login",
    data={
        "username": "demo_user",
        "password": "User123!"
    }
)

if login_response.status_code != 200:
    print("❌ Ошибка логина:", login_response.json())
    exit(1)

token = login_response.json()["access_token"]
headers = {
    "Authorization": f"Bearer {token}",
    "Content-Type": "application/json"
}

print("✅ Успешный логин")
print()

# Тест 1: Поиск за последние 30 дней БЕЗ других фильтров
print("=" * 70)
print("ТЕСТ 1: Поиск за последние 30 дней (БЕЗ CPV фильтра)")
print("=" * 70)

date_30_days_ago = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
today = datetime.now().strftime('%Y-%m-%d')

search_data = {
    "countries": [],
    "cpv_codes": [],
    "keywords": [],
    "exclude_keywords": [],
    "min_value": None,
    "max_value": None,
    "date_from": date_30_days_ago,
    "date_to": today,
    "limit": 5
}

print(f"Диапазон: {date_30_days_ago} -> {today}")
print("CPV коды: нет")
print()

response = requests.post(
    f"{BASE_URL}/api/search/tenders",
    headers=headers,
    json=search_data
)

if response.status_code == 200:
    result = response.json()
    print(f"✅ Найдено: {result['total']} тендеров")
    if result['total'] > 0:
        print("\nПервый тендер:")
        print(f"  ID: {result['results'][0]['notice_id']}")
        print(f"  Title: {result['results'][0]['title'][:80]}...")
        print(f"  Date: {result['results'][0]['publication_date']}")
else:
    print(f"❌ Ошибка: {response.status_code}")
    print(response.json())

print()
print()

# Тест 2: Поиск за последние 7 дней с CPV кодом
print("=" * 70)
print("ТЕСТ 2: Поиск за последние 7 дней С CPV кодом (45000000)")
print("=" * 70)

date_7_days_ago = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')

search_data_with_cpv = {
    "countries": [],
    "cpv_codes": ["45000000"],  # Construction work
    "keywords": [],
    "exclude_keywords": [],
    "min_value": None,
    "max_value": None,
    "date_from": date_7_days_ago,
    "date_to": today,
    "limit": 5
}

print(f"Диапазон: {date_7_days_ago} -> {today}")
print("CPV код: 45000000 (Construction work)")
print()

response = requests.post(
    f"{BASE_URL}/api/search/tenders",
    headers=headers,
    json=search_data_with_cpv
)

if response.status_code == 200:
    result = response.json()
    print(f"✅ Найдено: {result['total']} тендеров")
    if result['total'] > 0:
        print("\nПервый тендер:")
        print(f"  ID: {result['results'][0]['notice_id']}")
        print(f"  Title: {result['results'][0]['title'][:80]}...")
        print(f"  Date: {result['results'][0]['publication_date']}")
    else:
        print("\n⚠️ За последние 7 дней нет тендеров с CPV 45000000")
        print("Это нормально - попробуйте больший диапазон (30-90 дней)")
else:
    print(f"❌ Ошибка: {response.status_code}")
    print(response.json())

print()
print()

# Тест 3: Поиск БЕЗ дат (автоматический фильтр 6 месяцев)
print("=" * 70)
print("ТЕСТ 3: Поиск БЕЗ указания дат (автофильтр 6 месяцев)")
print("=" * 70)

search_data_auto = {
    "countries": [],
    "cpv_codes": ["45000000"],
    "keywords": [],
    "exclude_keywords": [],
    "min_value": None,
    "max_value": None,
    "date_from": None,
    "date_to": None,
    "limit": 5
}

print("Даты не указаны - должен применяться автоматический фильтр за 6 месяцев")
print("CPV код: 45000000")
print()

response = requests.post(
    f"{BASE_URL}/api/search/tenders",
    headers=headers,
    json=search_data_auto
)

if response.status_code == 200:
    result = response.json()
    print(f"✅ Найдено: {result['total']} тендеров")
    if result['total'] > 0:
        print("\nПервые 3 тендера:")
        for i, tender in enumerate(result['results'][:3], 1):
            print(f"\n  {i}. ID: {tender['notice_id']}")
            print(f"     Title: {tender['title'][:60]}...")
            print(f"     Date: {tender['publication_date']}")
else:
    print(f"❌ Ошибка: {response.status_code}")
    print(response.json())

print()
print("=" * 70)
