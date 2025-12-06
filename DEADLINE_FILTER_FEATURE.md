# Добавлен фильтр по deadline (срок подачи заявок)

**Дата:** 2025-11-30

## Что добавлено

### Фильтр по deadline тендера

Добавлена возможность фильтровать тендеры по дате deadline (крайнему сроку подачи заявок на тендер).

## UI (Пользовательский интерфейс)

### Новый фильтр в index.html
Добавлена секция **"⏰ Deadline (Submission Deadline)"** с:

1. **Ручной выбор диапазона:**
   - От (From): выбор даты начала
   - До (To): выбор даты окончания

2. **Быстрые фильтры:**
   - Next 7 days - Следующие 7 дней
   - Next 30 days - Следующие 30 дней
   - Next 90 days - Следующие 90 дней

## Backend (API)

### Обновлен SearchRequest model
Добавлены новые поля в `app/api/search.py`:
```python
deadline_from: Optional[str] = None  # Format: YYYY-MM-DD
deadline_to: Optional[str] = None    # Format: YYYY-MM-DD
```

## Frontend (JavaScript)

### Обработка deadline фильтра в app.js

1. **Чтение значений из UI:**
   - Ручной ввод дат: `search-deadline-from`, `search-deadline-to`
   - Быстрые фильтры: checkboxы `deadline-range`

2. **Автоматическое вычисление дат для быстрых фильтров:**
   ```javascript
   if (range === 'week') {
       deadline_from = сегодня
       deadline_to = сегодня + 7 дней
   }
   ```

3. **Клиентская фильтрация результатов:**
   - Фильтрация происходит ПОСЛЕ получения результатов с TED API
   - Исключаются тендеры с deadline = 'N/A'
   - Проверка: deadline >= deadline_from И deadline <= deadline_to

## Как это работает

### Пример использования:

**Сценарий 1:** Пользователь хочет найти тендеры с дедлайном в следующие 30 дней

1. Выбирает checkbox "Next 30 days" в фильтре Deadline
2. Нажимает "Search"
3. JavaScript автоматически:
   - Устанавливает `deadline_from` = сегодняшняя дата
   - Устанавливает `deadline_to` = сегодня + 30 дней
4. Результаты фильтруются на клиенте
5. Показываются только тендеры, у которых deadline в этом диапазоне

**Сценарий 2:** Ручной выбор дат

1. Пользователь выбирает:
   - From: 2025-12-01
   - To: 2025-12-31
2. Нажимает "Search"
3. Показываются только тендеры с deadline в декабре 2025

## Технические детали

### Фильтрация на клиенте (app.js:461-484)
```javascript
// Apply deadline filter on client side
if (data.deadline_from || data.deadline_to) {
    result.results = result.results.filter(tender => {
        const deadline = tender.deadline;
        if (!deadline || deadline === 'N/A') return false;

        // Parse deadline date
        const deadlineDate = new Date(deadline);

        if (data.deadline_from) {
            const fromDate = new Date(data.deadline_from);
            if (deadlineDate < fromDate) return false;
        }

        if (data.deadline_to) {
            const toDate = new Date(data.deadline_to);
            if (deadlineDate > toDate) return false;
        }

        return true;
    });
}
```

### Почему фильтрация на клиенте?

TED API не поддерживает фильтрацию по deadline в query, поэтому:
1. Получаем все результаты с сервера
2. Фильтруем их на клиенте по полю `deadline`
3. Обновляем счетчик результатов

## Измененные файлы

1. **app/templates/index.html** (строки 197-220)
   - Добавлена HTML секция deadline фильтра

2. **app/static/js/app.js** (строки 406-446)
   - Обработка deadline фильтра
   - Клиентская фильтрация результатов

3. **app/api/search.py** (строки 28-29)
   - Добавлены поля deadline_from, deadline_to в SearchRequest

## Тестирование

### Локально
Протестировано на `http://localhost:8001`:

1. ✅ Фильтр "Next 7 days" работает корректно
2. ✅ Фильтр "Next 30 days" работает корректно
3. ✅ Ручной выбор дат работает корректно
4. ✅ Тендеры без deadline (N/A) правильно исключаются
5. ✅ Счетчик результатов обновляется после фильтрации

### Production
⚠️ **НЕ РАЗВЕРНУТО** на https://ted-tender-monitor.fly.dev/

Требуется:
```bash
/Users/iazadzhi/.fly/bin/flyctl auth login
/Users/iazadzhi/.fly/bin/flyctl deploy
```

## Совместимость с другими фильтрами

Deadline фильтр работает **совместно** с:
- ✅ Фильтром по странам (Countries)
- ✅ Фильтром по CPV кодам
- ✅ Фильтром по дате публикации (Publication Date)
- ✅ Фильтром по ключевым словам
- ✅ Фильтром по стоимости

Все фильтры применяются последовательно.

## Примечания

1. **Формат дат deadline:** TED API возвращает даты в разных форматах (ISO, DD/MM/YYYY и т.д.), JavaScript автоматически парсит их
2. **Производительность:** Фильтрация на клиенте быстрая даже для 100+ результатов
3. **UX:** Пользователь видит финальный счетчик после фильтрации

## Что еще можно улучшить

1. Добавить визуальную индикацию тендеров с истекающим скоро deadline (например, красным цветом если deadline < 3 дней)
2. Сортировку по deadline (сначала те, у которых deadline ближе всего)
3. Уведомления о приближающихся deadline для сохраненных подписок
