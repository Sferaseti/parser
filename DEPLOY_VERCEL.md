# Деплой TED Tender Monitor на Vercel

## 📋 Подготовка к деплою

### 1. Установите Vercel CLI (если еще не установлен)

```bash
npm install -g vercel
```

### 2. Инициализируйте Git репозиторий (если еще не создан)

```bash
cd /Users/iazadzhi/Documents/trae_projects/parser
git init
git add .
git commit -m "Initial commit for Vercel deployment"
```

### 3. Создайте аккаунт на Vercel

Перейдите на https://vercel.com и зарегистрируйтесь (можно через GitHub)

## 🚀 Деплой проекта

### Вариант 1: Через Vercel CLI (рекомендуется)

1. **Авторизуйтесь в Vercel:**
```bash
vercel login
```

2. **Запустите деплой:**
```bash
vercel
```

3. **Следуйте инструкциям:**
   - Set up and deploy? → Yes
   - Which scope? → выберите ваш аккаунт
   - Link to existing project? → No
   - What's your project's name? → ted-tender-monitor
   - In which directory is your code located? → ./
   - Want to override settings? → No

4. **Деплой на production:**
```bash
vercel --prod
```

### Вариант 2: Через GitHub + Vercel Dashboard

1. **Загрузите проект на GitHub:**
```bash
# Создайте репозиторий на GitHub, затем:
git remote add origin https://github.com/ваш-username/ted-tender-monitor.git
git branch -M main
git push -u origin main
```

2. **Подключите репозиторий в Vercel:**
   - Откройте https://vercel.com/dashboard
   - Нажмите "Add New..." → "Project"
   - Импортируйте ваш GitHub репозиторий
   - Vercel автоматически определит настройки из vercel.json
   - Нажмите "Deploy"

## ⚙️ Настройка переменных окружения

В Vercel Dashboard добавьте следующие environment variables:

1. Перейдите в: Project Settings → Environment Variables

2. Добавьте переменные:

```bash
# JWT Secret (создайте случайную строку)
SECRET_KEY=your-super-secret-jwt-key-here-generate-random-string

# Database (для production используйте внешнюю БД)
# Для начала можно использовать SQLite, но для production лучше PostgreSQL
DATABASE_URL=sqlite:///./saas_tenders.db

# (Опционально) Email настройки для уведомлений
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password

# (Опционально) Telegram настройки
TELEGRAM_BOT_TOKEN=your-telegram-bot-token
```

## 🗄️ База данных для Production

⚠️ **Важно:** SQLite не рекомендуется для production на Vercel из-за serverless архитектуры.

### Рекомендуемые варианты:

#### 1. Vercel Postgres (рекомендуется)
```bash
# Установите Vercel Postgres через Dashboard
# Затем обновите DATABASE_URL в environment variables
```

#### 2. Supabase (бесплатный tier)
1. Создайте проект на https://supabase.com
2. Получите connection string
3. Обновите DATABASE_URL в Vercel

#### 3. PlanetScale (MySQL)
1. Создайте БД на https://planetscale.com
2. Получите connection string
3. Обновите DATABASE_URL в Vercel

## 📁 Структура файлов для Vercel

```
parser/
├── api/
│   └── index.py          # ✅ Создан - entry point для Vercel
├── app/
│   ├── main.py           # FastAPI приложение
│   ├── api/              # API роуты
│   ├── static/           # Статические файлы
│   └── templates/        # HTML шаблоны
├── vercel.json           # ✅ Создан - конфигурация Vercel
├── requirements.txt      # ✅ Обновлен - зависимости Python
└── DEPLOY_VERCEL.md      # ✅ Создан - эта инструкция
```

## 🔧 Особенности Vercel деплоя

### 1. Serverless функции
- Vercel запускает FastAPI как serverless функции
- Каждый запрос создает новый экземпляр
- APScheduler не будет работать в serverless среде

### 2. Background jobs (мониторинг тендеров)
Для фоновых задач используйте:
- **Vercel Cron Jobs**: добавьте в vercel.json
- **Внешний сервис**: Railway, Render, или Heroku для background worker

Пример добавления Cron Job в vercel.json:
```json
{
  "crons": [{
    "path": "/api/admin/trigger-monitoring",
    "schedule": "0 * * * *"
  }]
}
```

### 3. Статические файлы
- Файлы из `app/static/` автоматически обслуживаются
- CSS, JS, изображения доступны по `/static/...`

## 🌐 После деплоя

1. **Получите URL:**
   - Production: `https://ted-tender-monitor.vercel.app`
   - Или ваш custom domain

2. **Проверьте работу:**
   ```
   https://your-app.vercel.app/          # Главная страница
   https://your-app.vercel.app/docs      # API документация
   https://your-app.vercel.app/health    # Health check
   ```

3. **Создайте первого пользователя:**
   - Откройте сайт
   - Перейдите в Register
   - Зарегистрируйтесь

## 🐛 Troubleshooting

### Ошибка: "Module not found"
- Проверьте requirements.txt
- Убедитесь что все зависимости указаны с версиями

### Ошибка: "Database locked" (SQLite)
- Используйте внешнюю PostgreSQL БД для production

### Статические файлы не загружаются
- Проверьте routes в vercel.json
- Убедитесь что пути начинаются с `/static/`

### APScheduler не работает
- Это нормально для serverless
- Используйте Vercel Cron Jobs или внешний worker

## 📊 Мониторинг

Vercel предоставляет:
- Real-time logs
- Analytics
- Performance metrics
- Error tracking

Доступ в Dashboard → Analytics

## 🔄 Обновление приложения

### Автоматический деплой (если используете GitHub):
```bash
git add .
git commit -m "Update application"
git push
# Vercel автоматически задеплоит изменения
```

### Ручной деплой через CLI:
```bash
vercel --prod
```

## 💰 Стоимость

- **Hobby Plan**: бесплатно
  - 100 GB bandwidth/месяц
  - Serverless функции: 100 GB-hours
  - Подходит для тестирования

- **Pro Plan**: $20/месяц
  - 1 TB bandwidth
  - Больше serverless function executions
  - Custom domains
  - Password protection

## ✅ Checklist перед деплоем

- [ ] vercel.json создан
- [ ] requirements.txt обновлен
- [ ] api/index.py создан
- [ ] .gitignore настроен (исключить .env, *.db, __pycache__)
- [ ] Переменные окружения настроены в Vercel
- [ ] База данных для production выбрана
- [ ] Первый тест деплой выполнен

## 🎉 Готово!

После выполнения всех шагов ваше приложение будет доступно онлайн 24/7!

URL: `https://ваш-проект.vercel.app`

---

**Поддержка:**
- Vercel Docs: https://vercel.com/docs
- FastAPI on Vercel: https://vercel.com/guides/deploying-fastapi-with-vercel
