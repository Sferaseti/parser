# Настройка Persistent Storage для базы данных

## Проблема
База данных SQLite сбрасывается при каждом перезапуске контейнера на Fly.io, что приводит к потере пользователей и данных.

## Решение
Используем Fly.io persistent volumes для хранения базы данных.

## Что уже сделано

✅ Обновлен `fly.toml` - добавлена секция `[mounts]`
✅ Обновлен `app/database.py` - база данных будет сохраняться в `/data/saas_tenders.db`

## Шаги для развертывания

### 1. Авторизация в Fly.io

```bash
/Users/iazadzhi/.fly/bin/flyctl auth login
```

Откроется браузер для авторизации.

### 2. Создание persistent volume

```bash
/Users/iazadzhi/.fly/bin/flyctl volumes create data --size 1 --region ams --app ted-tender-monitor
```

Это создаст volume размером 1GB в регионе Amsterdam (ams).

**Важно**: Бесплатный tier Fly.io включает 3GB persistent volumes бесплатно.

### 3. Развертывание приложения

```bash
/Users/iazadzhi/.fly/bin/flyctl deploy
```

### 4. Создание пользователей

После успешного развертывания создайте пользователей через API:

```bash
# Создать demo пользователя
curl -X POST https://ted-tender-monitor.fly.dev/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "username": "demo_user",
    "password": "User123!",
    "company_name": "Demo Company Ltd"
  }'
```

### 5. Проверка

```bash
# Посмотреть статус
/Users/iazadzhi/.fly/bin/flyctl status

# Посмотреть логи
/Users/iazadzhi/.fly/bin/flyctl logs

# Проверить volumes
/Users/iazadzhi/.fly/bin/flyctl volumes list

# Открыть приложение
/Users/iazadzhi/.fly/bin/flyctl open
```

## Преимущества

- ✅ База данных сохраняется между перезапусками
- ✅ Пользователи не теряются
- ✅ Подписки и настройки сохраняются
- ✅ Бесплатно в пределах 3GB

## Технические детали

### Изменения в `fly.toml`

```toml
[mounts]
  source = "data"
  destination = "/data"
```

### Изменения в `app/database.py`

```python
IS_FLY = os.path.exists('/data')  # Fly.io persistent volume

if IS_VERCEL:
    DATABASE_URL = "sqlite:////tmp/saas_tenders.db"
elif IS_FLY:
    # On Fly.io, use persistent volume
    DATABASE_URL = "sqlite:////data/saas_tenders.db"
else:
    # Local development
    DATABASE_URL = "sqlite:///./saas_tenders.db"
```

## Важные замечания

1. **Volume привязан к региону**: Volume создается в конкретном регионе (ams). Если вы переместите приложение в другой регион, нужно будет создать новый volume.

2. **Бэкапы**: Рекомендуется периодически делать бэкапы базы данных:
```bash
/Users/iazadzhi/.fly/bin/flyctl ssh console
cp /data/saas_tenders.db /tmp/backup.db
exit
/Users/iazadzhi/.fly/bin/flyctl sftp get /tmp/backup.db ./backup-$(date +%Y%m%d).db
```

3. **Масштабирование**: Persistent volumes не могут быть разделены между несколькими машинами. Если нужно масштабирование, рассмотрите PostgreSQL.

## Альтернатива: PostgreSQL

Если приложение вырастет, можно мигрировать на PostgreSQL:

```bash
/Users/iazadzhi/.fly/bin/flyctl postgres create --name ted-tender-db --region ams
/Users/iazadzhi/.fly/bin/flyctl postgres attach ted-tender-db
```

Тогда нужно будет обновить `requirements.txt`:
```
psycopg2-binary==2.9.9
```

И `app/database.py`:
```python
DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///./saas_tenders.db')
```

## Стоимость

- Volume 1GB: **Бесплатно** (в пределах 3GB)
- Машина shared-cpu-1x: **Бесплатно** (в пределах лимитов)
- PostgreSQL: **Бесплатно** (в пределах лимитов)

Платежная карта требуется только для защиты от злоупотреблений, списаний не будет при использовании в пределах бесплатного tier.
