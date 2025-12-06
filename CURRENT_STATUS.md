# TED Tender Monitor - Current Status

**Дата обновления:** 2025-11-30

## ✅ Исправлено

### 1. **Сортировка тендеров (ИСПРАВЛЕНО)**
- **Проблема:** Старые тендеры показывались первыми вместо новых
- **Решение:** Исправлена логика сортировки с использованием кортежей
- **Результат:**
  - Новые тендеры (2025-11-30) показываются первыми
  - Старые тендеры (2016-05-15) в конце
  - Тендеры без дат (N/A) в самом конце
- **Файл:** `app/api/search.py:237-248`
- **Тест:** `test_sorting_fix.py` ✅ ПРОЙДЕН

### 2. **Пользователь demo_user создан заново**
- **Логин:** demo_user
- **Пароль:** User123!
- **Email:** user@example.com
- **Статус:** ✅ Создан на https://ted-tender-monitor.fly.dev/

## ⚠️ Важно! Необходимо развертывание

### Исправления реализованы ТОЛЬКО ЛОКАЛЬНО
Следующие исправления работают на `http://localhost:8001`, но **НЕ развернуты** на Fly.io:

1. ✅ **Сортировка** (новые первыми) - ЛОКАЛЬНО
2. ✅ **Фильтр 6 месяцев** - ЛОКАЛЬНО
3. ✅ **Persistent storage** (база данных не сбрасывается) - НЕ РАЗВЕРНУТО

### Production (https://ted-tender-monitor.fly.dev/)
На продакшене **ВСЕ ЕЩЕ**:
- ❌ Показываются тендеры 2016 года
- ❌ Старые тендеры первыми
- ❌ База данных сбрасывается при перезапуске

## 📋 Что нужно сделать для развертывания

### Вариант 1: Автоматическое развертывание (требует авторизацию)
```bash
# 1. Авторизация в Fly.io
/Users/iazadzhi/.fly/bin/flyctl auth login

# 2. Создание persistent volume (только первый раз)
/Users/iazadzhi/.fly/bin/flyctl volumes create data --size 1 --region ams --app ted-tender-monitor

# 3. Развертывание
/Users/iazadzhi/.fly/bin/flyctl deploy
```

### Вариант 2: Использование скрипта
```bash
./deploy.sh
```

## 🧪 Локальное тестирование

Все исправления протестированы и работают на `http://localhost:8001`:

```bash
# Запустить локальный сервер
python3 run_saas.py

# Тесты
python3 test_date_filter.py    # ✅ ПРОЙДЕН
python3 test_sorting_fix.py    # ✅ ПРОЙДЕН
```

## 📊 Технические детали исправления

### Сортировка (app/api/search.py)
```python
def get_sort_key(tender):
    pub_date = tender.get('publication_date', 'N/A')
    if pub_date == 'N/A' or not pub_date or pub_date == '':
        return (0, '')  # Низкий приоритет - в конце
    return (1, pub_date)  # Высокий приоритет - сначала новые

# reverse=True: (1, '2025-11-30') > (1, '2025-11-29') > ... > (0, '')
tenders.sort(key=get_sort_key, reverse=True)
```

### Фильтр 6 месяцев (ted_parser.py)
```python
if not date_from:
    six_months_ago = (datetime.now() - timedelta(days=180)).strftime('%Y%m%d')
    query_parts.append(f"PD>={six_months_ago}")
```

### Persistent Storage (fly.toml)
```toml
[mounts]
  source = "data"
  destination = "/data"
```

## 🔑 Доступы

### Production
- **URL:** https://ted-tender-monitor.fly.dev/
- **Username:** demo_user
- **Password:** User123!

### Локальный сервер
- **URL:** http://localhost:8001
- **Username:** demo_user
- **Password:** User123!

## 📝 Следующие шаги

1. **Авторизоваться в Fly.io** (`flyctl auth login`)
2. **Создать persistent volume** (команда выше)
3. **Развернуть обновления** (`flyctl deploy`)
4. **Проверить работу** на https://ted-tender-monitor.fly.dev/

После развертывания:
- ✅ Сортировка будет работать правильно
- ✅ Тендеры будут только за последние 6 месяцев
- ✅ База данных НЕ будет сбрасываться
- ✅ Пользователям НЕ нужно будет заново создавать аккаунты
