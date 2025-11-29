# TED Tender Monitor - Доступы

## 🌐 URL Приложения
**Production (Fly.io)**: https://ted-tender-monitor.fly.dev/

## 📱 Основные страницы

- **Главная**: https://ted-tender-monitor.fly.dev/
- **Регистрация**: https://ted-tender-monitor.fly.dev/#register
- **Вход**: https://ted-tender-monitor.fly.dev/#login
- **API Документация**: https://ted-tender-monitor.fly.dev/docs
- **Health Check**: https://ted-tender-monitor.fly.dev/health

## 🔑 Доступы к аккаунтам

### 👑 ADMIN АККАУНТ
```
Email:    admin@ted-monitor.com
Username: admin
Password: Admin123!
Company:  TED Monitor Administration
```

### 👤 DEMO ПОЛЬЗОВАТЕЛЬ
```
Email:    user@example.com
Username: demo_user
Password: User123!
Company:  Demo Company Ltd
```

### Вход в систему
1. Откройте https://ted-tender-monitor.fly.dev/
2. Прокрутите до секции "Login"
3. Введите username и password
4. Нажмите "Login"

### Функции после входа:
- Поиск тендеров по 27 странам ЕС
- Создание подписок с фильтрами
- Email уведомления о новых тендерах
- Telegram уведомления (опционально)

## 🔧 API Endpoints

Для программного доступа используйте следующие endpoints:

### Аутентификация
```bash
# Регистрация
POST https://ted-tender-monitor.fly.dev/api/auth/register
Content-Type: application/json

{
  "email": "your@email.com",
  "password": "yourpassword",
  "company_name": "Your Company"
}

# Вход (получение токена)
POST https://ted-tender-monitor.fly.dev/api/auth/login
Content-Type: application/x-www-form-urlencoded

username=your@email.com&password=yourpassword
```

### Поиск тендеров
```bash
# Поиск с фильтрами
POST https://ted-tender-monitor.fly.dev/api/tenders/search
Authorization: Bearer YOUR_TOKEN
Content-Type: application/json

{
  "keywords": ["software", "IT"],
  "countries": ["PL", "CZ"],
  "min_value": 50000,
  "max_value": 500000
}
```

### Управление подписками
```bash
# Создать подписку
POST https://ted-tender-monitor.fly.dev/api/subscriptions/
Authorization: Bearer YOUR_TOKEN
Content-Type: application/json

{
  "name": "IT tenders in Poland",
  "keywords": ["software"],
  "countries": ["PL"],
  "min_value": 50000,
  "notification_email": true
}

# Получить мои подписки
GET https://ted-tender-monitor.fly.dev/api/subscriptions/
Authorization: Bearer YOUR_TOKEN
```

## 🛠 Fly.io Управление

### Просмотр логов
```bash
flyctl logs --app ted-tender-monitor
```

### Статус приложения
```bash
flyctl status --app ted-tender-monitor
```

### Перезапуск
```bash
flyctl apps restart ted-tender-monitor
```

### SSH доступ к машине
```bash
flyctl ssh console --app ted-tender-monitor
```

## 📊 Мониторинг

### Health Check
```bash
curl https://ted-tender-monitor.fly.dev/health
```

Ответ:
```json
{
  "status": "healthy",
  "environment": "local",
  "scheduler_running": true
}
```

## 🔐 Безопасность

- **HTTPS**: Включён автоматически через Fly.io
- **JWT токены**: Используются для API аутентификации
- **Bcrypt**: Пароли хешируются с использованием bcrypt
- **Environment variables**: Чувствительные данные в переменных окружения

## 💡 Рекомендации для Production

1. **Установите SECRET_KEY** в переменные окружения Fly.io:
   ```bash
   flyctl secrets set SECRET_KEY="ваш-секретный-ключ-минимум-32-символа" --app ted-tender-monitor
   ```

2. **Настройте Email SMTP** для уведомлений:
   ```bash
   flyctl secrets set SMTP_HOST="smtp.gmail.com" --app ted-tender-monitor
   flyctl secrets set SMTP_PORT="587" --app ted-tender-monitor
   flyctl secrets set SMTP_USER="your@gmail.com" --app ted-tender-monitor
   flyctl secrets set SMTP_PASSWORD="your-app-password" --app ted-tender-monitor
   ```

3. **Настройте Telegram Bot** (опционально):
   ```bash
   flyctl secrets set TELEGRAM_BOT_TOKEN="your-bot-token" --app ted-tender-monitor
   ```

4. **Создайте persistent volume** для SQLite:
   ```bash
   flyctl volumes create data --size 1 --region ams --app ted-tender-monitor
   ```

   Затем обновите `fly.toml`:
   ```toml
   [mounts]
     source = "data"
     destination = "/data"
   ```

   И измените `app/database.py`:
   ```python
   DATABASE_URL = "sqlite:////data/saas_tenders.db"
   ```

5. **Рассмотрите миграцию на PostgreSQL** для production:
   ```bash
   flyctl postgres create --name ted-tender-db --region ams
   flyctl postgres attach ted-tender-db --app ted-tender-monitor
   ```

## 📞 Поддержка

- **Fly.io Dashboard**: https://fly.io/dashboard/iazadzhi-roman
- **API Docs**: https://ted-tender-monitor.fly.dev/docs
- **Логи**: `flyctl logs --app ted-tender-monitor`

## ✅ Статус развёртывания

- ✅ Приложение развёрнуто и работает
- ✅ HTTPS включён
- ✅ Health check проходит
- ✅ Background scheduler запущен
- ✅ API документация доступна
- ⚠️ Рекомендуется настроить persistent volume для базы данных
- ⚠️ Рекомендуется добавить SECRET_KEY в переменные окружения
