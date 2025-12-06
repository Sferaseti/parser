# Обновления TED Tender Monitor

## Дата: 2025-11-29

### ✅ Реализованные функции:

#### 1. **Фильтр по дате публикации**
- Добавлен UI-фильтр с ручным выбором диапазона дат (От/До)
- Быстрые фильтры: Сегодня, Последние 7 дней, 30 дней, 90 дней
- Реализовано в: `app/templates/index.html`, `app/static/js/app.js`

#### 2. **Сортировка по дате (новые первыми)**
- Тендеры автоматически сортируются по дате публикации в убывающем порядке
- Используется сортировка на уровне TED API (`sort: ['-PD']`)
- Дополнительная сортировка на backend для надежности
- Реализовано в: `ted_parser.py:137`, `app/api/search.py:237-245`

#### 3. **Ограничение выдачи последними 6 месяцами**
- Все запросы автоматически фильтруются: только тендеры за последние 180 дней
- Применяется всегда, независимо от других фильтров
- Формат запроса: `PD>={дата_6_месяцев_назад}`
- Реализовано в: `ted_parser.py:126-136`

#### 4. **Отображение информации о тендере**
- ✅ Стоимость тендера (уже было реализовано)
- ✅ Контактная информация покупателя:
  - Email
  - Телефон
  - Веб-сайт
  - Контактное лицо
- Отображается в: `app/static/js/app.js:514-567`

#### 5. **Persistent Storage для базы данных**
- Обновлен `fly.toml` с секцией `[mounts]`
- База данных теперь сохраняется в `/data/saas_tenders.db` на Fly.io
- Пользователи больше не сбрасываются при перезапуске контейнера
- Реализовано в: `fly.toml:24-26`, `app/database.py:13-23`

#### 6. **Автоматизация развертывания**
- Создан скрипт `deploy.sh` для автоматического деплоя
- Скрипт создает persistent volume и деплоит приложение
- Документация: `DEPLOY_PERSISTENT_STORAGE.md`

## Технические детали

### Изменения в API запросах TED

**Добавлены параметры:**
```python
# ted_parser.py
payload = {
    'query': query,
    'fields': [...],
    'page': page,
    'limit': min(limit, 100),
    'sort': ['-PD']  # Сортировка по дате публикации (новые первыми)
}
```

**Пример построения query:**
```python
# Всегда добавляется фильтр по последним 6 месяцам
six_months_ago = (datetime.now() - timedelta(days=180)).strftime('%Y%m%d')
date_filter = f"PD>={six_months_ago}"

# Если есть другие фильтры (страны, CPV, даты пользователя)
query = f"{user_filters} AND {date_filter}"
```

**Пример полного query:**
```
classification-cpv=45000000 AND buyer-country=DEU AND PD>=20250529
```

### Изменения в базе данных

**Конфигурация:**
```python
# app/database.py
IS_FLY = os.path.exists('/data')  # Fly.io persistent volume

if IS_VERCEL:
    DATABASE_URL = "sqlite:////tmp/saas_tenders.db"
elif IS_FLY:
    DATABASE_URL = "sqlite:////data/saas_tenders.db"  # Persistent
else:
    DATABASE_URL = "sqlite:///./saas_tenders.db"  # Local
```

### Fly.io Configuration

**fly.toml:**
```toml
[mounts]
  source = "data"
  destination = "/data"
```

## Доступ к приложению

- **URL**: https://ted-tender-monitor.fly.dev
- **Демо-пользователь**:
  - Username: `demo_user`
  - Password: `User123!`

## Развертывание изменений

### Автоматическое (рекомендуется):
```bash
./deploy.sh
```

### Ручное:
```bash
# 1. Авторизация
/Users/iazadzhi/.fly/bin/flyctl auth login

# 2. Создание volume (только первый раз)
/Users/iazadzhi/.fly/bin/flyctl volumes create data --size 1 --region ams --app ted-tender-monitor

# 3. Развертывание
/Users/iazadzhi/.fly/bin/flyctl deploy
```

## Следующие шаги (опционально)

1. **Добавить индексы в базу данных** для ускорения поиска по email/username
2. **Настроить бэкапы** SQLite базы данных
3. **Миграция на PostgreSQL** если потребуется масштабирование
4. **Добавить кэширование** результатов поиска (Redis)
5. **Реализовать rate limiting** для защиты от злоупотреблений

## Тестирование

Все изменения протестированы локально на `http://localhost:8001`

**Проверено:**
- ✅ Фильтрация по дате работает
- ✅ Сортировка выводит новые тендеры первыми
- ✅ Ограничение 6 месяцами применяется автоматически
- ✅ Контактная информация отображается корректно
- ✅ Стоимость тендера показывается в результатах

## Файлы изменений

- `ted_parser.py` - добавлена сортировка и ограничение по 6 месяцам
- `app/api/search.py` - добавлена дополнительная сортировка на backend
- `app/templates/index.html` - добавлен UI фильтр по дате
- `app/static/js/app.js` - обработка фильтра по дате
- `app/database.py` - поддержка persistent volume на Fly.io
- `fly.toml` - конфигурация монтирования volume
- `deploy.sh` - скрипт автоматического развертывания
- `DEPLOY_PERSISTENT_STORAGE.md` - документация по persistent storage
