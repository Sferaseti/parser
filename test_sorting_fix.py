#!/usr/bin/env python3
"""
Тест сортировки тендеров - проверка что новые первыми, старые последними, N/A в конце
"""

# Тестовые данные
tenders = [
    {'publication_date': '2016-05-15', 'title': 'Old tender'},
    {'publication_date': '2025-11-30', 'title': 'Newest tender'},
    {'publication_date': 'N/A', 'title': 'No date tender'},
    {'publication_date': '2025-06-10', 'title': 'Middle tender'},
    {'publication_date': '2025-11-29', 'title': 'Recent tender'},
]

print("=" * 70)
print("ТЕСТ СОРТИРОВКИ ТЕНДЕРОВ")
print("=" * 70)
print("\nИсходные данные:")
for i, t in enumerate(tenders, 1):
    print(f"{i}. {t['publication_date']} - {t['title']}")

# Функция сортировки (новая версия)
def get_sort_key(tender):
    pub_date = tender.get('publication_date', 'N/A')
    # Если даты нет, возвращаем (0, '') - низкий приоритет
    # Если дата есть, возвращаем (1, дата) - высокий приоритет
    if pub_date == 'N/A' or not pub_date or pub_date == '':
        return (0, '')  # С reverse=True будет в конце
    return (1, pub_date)  # С reverse=True новые даты будут первыми

# Сортируем
tenders.sort(key=get_sort_key, reverse=True)

print("\nПосле сортировки (НОВАЯ ВЕРСИЯ с инвертированными кортежами):")
for i, t in enumerate(tenders, 1):
    key = get_sort_key(t)
    print(f"{i}. {t['publication_date']} - {t['title']} (key={key})")

# Проверка
expected_order = [
    '2025-11-30',  # Самый новый
    '2025-11-29',  # Второй по новизне
    '2025-06-10',  # Средний
    '2016-05-15',  # Старый (будет отфильтрован 6-месячным фильтром)
    'N/A'          # Без даты - в конце
]

actual_order = [t['publication_date'] for t in tenders]

print("\nОжидаемый порядок:", expected_order)
print("Фактический порядок:", actual_order)

if actual_order == expected_order:
    print("\n✅ ТЕСТ ПРОЙДЕН: Сортировка работает правильно!")
    print("   - Новые тендеры первыми")
    print("   - Старые тендеры последними")
    print("   - N/A в самом конце")
else:
    print("\n❌ ТЕСТ НЕ ПРОЙДЕН: Порядок неправильный!")

print("\n" + "=" * 70)
