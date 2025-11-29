# 🚀 Быстрый деплой на Vercel

## Вариант 1: Через Vercel CLI (5 минут)

### 1. Установите Vercel CLI
```bash
npm install -g vercel
```

### 2. Авторизуйтесь
```bash
vercel login
```

### 3. Задеплойте проект
```bash
cd /Users/iazadzhi/Documents/trae_projects/parser
vercel --prod
```

Следуйте инструкциям в терминале:
- Project name: `ted-tender-monitor`
- Остальное оставьте по умолчанию

### 4. Готово!
Ваш проект доступен по ссылке, которую покажет Vercel.

---

## Вариант 2: Через GitHub (10 минут)

### 1. Создайте репозиторий на GitHub
Перейдите на https://github.com/new и создайте новый репозиторий с именем `ted-tender-monitor`

### 2. Загрузите код
```bash
cd /Users/iazadzhi/Documents/trae_projects/parser
git remote add origin https://github.com/ВАШ-USERNAME/ted-tender-monitor.git
git branch -M main
git push -u origin main
```

### 3. Подключите к Vercel
1. Откройте https://vercel.com/new
2. Импортируйте ваш GitHub репозиторий
3. Нажмите **Deploy**

### 4. Готово!
Приложение автоматически задеплоится.

---

## ⚙️ После деплоя

### Добавьте переменные окружения:

В Vercel Dashboard → Settings → Environment Variables добавьте:

```
SECRET_KEY=ваш-случайный-секретный-ключ-минимум-32-символа
DATABASE_URL=sqlite:///./saas_tenders.db
```

💡 **Совет**: Для генерации SECRET_KEY выполните:
```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

---

## 🎉 Ваш сайт готов!

URL: `https://ted-tender-monitor.vercel.app`

Теперь можно:
- ✅ Регистрироваться и логиниться
- ✅ Искать тендеры с автопереводом на русский
- ✅ Создавать подписки
- ✅ Просматривать контакты заказчиков

---

## 📚 Полная документация

Смотрите [DEPLOY_VERCEL.md](DEPLOY_VERCEL.md) для подробной информации о:
- Настройке базы данных для production
- Настройке фоновых задач (cron jobs)
- Troubleshooting
- Custom domains
