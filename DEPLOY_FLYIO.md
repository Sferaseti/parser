# TED Tender Monitor - Развёртывание на Fly.io

## Статус

✅ Fly.io CLI установлен
✅ Авторизация выполнена
✅ Dockerfile создан
⚠️ **Требуется добавить платёжную информацию**

## Что нужно сделать

### Шаг 1: Добавить платёжную информацию

Fly.io требует привязать карту даже для бесплатного использования (для предотвращения злоупотреблений).

1. Откройте: https://fly.io/dashboard/iazadzhi-roman/billing
2. Добавьте платёжный метод (кредитную карту)
3. **Не беспокойтесь**: Бесплатный tier включает:
   - Shared-cpu-1x машина с 256MB RAM (бесплатно)
   - 3GB persistent volume (бесплатно)
   - Списаний не будет, если не превысите лимиты

### Шаг 2: Завершить развёртывание

После добавления карты выполните:

```bash
# Установите токен (уже сохранён)
export FLY_API_TOKEN="ваш_токен"

# Запустите приложение
/Users/iazadzhi/.fly/bin/flyctl launch --name ted-tender-monitor --region ams

# Выберите опции:
# - Postgres database? NO (используем SQLite)
# - Redis? NO
# - Deploy now? YES

# Дождитесь завершения развёртывания
# URL будет: https://ted-tender-monitor.fly.dev
```

### Шаг 3: Настроить persistent storage (опционально)

Для сохранения SQLite базы данных между перезапусками:

```bash
# Создать volume
/Users/iazadzhi/.fly/bin/flyctl volumes create data --size 1 --region ams

# Добавить в fly.toml:
[mounts]
  source = "data"
  destination = "/data"
```

Затем обновите `app/database.py`:
```python
DATABASE_URL = "sqlite:////data/saas_tenders.db"
```

### Шаг 4: Проверить работу

```bash
# Открыть приложение в браузере
/Users/iazadzhi/.fly/bin/flyctl open

# Посмотреть логи
/Users/iazadzhi/.fly/bin/flyctl logs

# Проверить статус
/Users/iazadzhi/.fly/bin/flyctl status
```

## Альтернативы Fly.io (если не хотите привязывать карту)

### 1. **Render.com** (Рекомендуется)
- Полностью бесплатный tier без карты
- 750 часов в месяц бесплатно
- Автоматический SSL

```bash
# Простое развёртывание через GitHub
1. Push код на GitHub
2. Зайти на render.com
3. Выбрать "New Web Service"
4. Подключить GitHub репозиторий
5. Настройки:
   - Build Command: pip install -r requirements.txt
   - Start Command: uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

### 2. **Railway.app**
- $5 бесплатных кредитов в месяц
- Простой deploy через GitHub
- Встроенная PostgreSQL

```bash
npm install -g @railway/cli
railway login
railway init
railway up
```

### 3. **PythonAnywhere**
- Бесплатный tier без карты
- Простой в настройке
- https://www.pythonanywhere.com

## Что уже готово

✅ **Dockerfile** - оптимизирован для production
✅ **.dockerignore** - исключает ненужные файлы
✅ **Fly.io CLI** - установлен и настроен
✅ **Авторизация** - токен работает

## Локальный запуск

Ваше приложение отлично работает локально:

```bash
python3 run_saas.py
# Откройте http://localhost:8000
```

## Помощь

Если нужна помощь с развёртыванием, дайте знать!
