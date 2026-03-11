// Translations for TED Tender Monitor
const translations = {
    ru: {
        // Header
        'app.title': 'TED Мониторинг Тендеров',
        'app.subtitle': 'Мониторинг европейских тендеров с настраиваемыми фильтрами',

        // Navigation
        'nav.search': 'Поиск',
        'nav.subscriptions': 'Мои подписки',
        'nav.settings': 'Мои настройки',
        'nav.admin': 'Админ',

        // Auth
        'auth.login': 'Вход',
        'auth.register': 'Регистрация',
        'auth.username': 'Имя пользователя',
        'auth.email': 'Email',
        'auth.password': 'Пароль',
        'auth.password.min': 'Пароль (мин. 6 символов)',
        'auth.company': 'Название компании (необязательно)',
        'auth.button.login': 'Войти',
        'auth.button.register': 'Зарегистрироваться',
        'auth.logout': 'Выход',
        'auth.success.registration': 'Регистрация успешна! Теперь войдите в систему.',

        // Search
        'search.title': 'Поиск тендеров',
        'search.countries': 'Страны',
        'search.cpv': 'Категории CPV',
        'search.notice.type': 'Тип извещения',
        'search.procurement.type': 'Тип закупки',
        'search.procurement.level': 'Уровень закупки',
        'search.participation.format': 'Формат участия',
        'search.documentation.language': 'Язык документации',
        'search.nature.of.contract': 'Природа договора',
        'level.all': 'Все',
        'level.national': 'Национальный',
        'level.regional': 'Региональный/муниципальный',
        'level.private': 'Частные компании',
        'participation.solo': 'Самостоятельное участие',
        'participation.consortium': 'Консорциум',
        'participation.subcontract': 'Субподряд',
        'nature.goods': 'Поставки',
        'nature.services': 'Услуги',
        'nature.works': 'Работы',
        'nature.rd': 'R&D',
        'search.value': 'Ориентировочная стоимость (EUR)',
        'search.value.from': 'От',
        'search.value.to': 'До',
        'search.value.no.limit': 'Без ограничений',
        'search.date.publication': 'Дата публикации',
        'search.deadline': 'Срок подачи заявок',
        'search.keywords': 'Ключевые слова',
        'search.keywords.include': 'Включить слова (через запятую)',
        'search.keywords.exclude': 'Исключить слова (через запятую)',
        'search.button.search': 'Поиск тендеров',
        'search.button.export': 'Выгрузить все в Excel',
        'search.button.save': 'Сохранить как подписку',
        'search.button.clear': 'Очистить все фильтры',
        'search.loading': 'Поиск тендеров...',
        'search.no.results': 'Тендеры не найдены по заданным критериям.',

        // Sort
        'sort.label': 'Сортировать по дате публикации:',
        'sort.newest': 'От новых к старым',
        'sort.oldest': 'От старых к новым',

        // Results
        'results.title': 'Результаты поиска',
        'results.total': 'Всего найдено:',
        'results.tenders': 'тендеров',
        'results.sorted': 'отсортировано',
        'results.shown': 'Показаны:',
        'results.page': 'страница',
        'results.of': 'из',
        'results.load.more': 'Нажмите "Загрузить еще" для просмотра следующих результатов',
        'results.load.more.button': 'Загрузить еще',
        'results.load.more.100': 'Загрузить еще 100 результатов',
        'results.no.more': 'Больше результатов нет',

        // Settings
        'settings.title': 'Мои настройки',
        'settings.subtitle': 'Настройте получение рассылок и файлов',
        'settings.delivery.title': 'Доставка рассылок',
        'settings.email.enabled': 'Отправлять на Email',
        'settings.telegram.enabled': 'Отправлять в Telegram',
        'settings.time': 'Время (HH:MM)',
        'settings.timezone': 'Часовой пояс',

        // Tender card
        'tender.notice.id': 'ID извещения:',
        'tender.type': 'Тип:',
        'tender.type.competition': 'Конкурс',
        'tender.type.result': 'Результат',
        'tender.publication.date': 'Дата публикации:',
        'tender.deadline': 'Дедлайн подачи:',
        'tender.budget': 'Бюджет:',
        'tender.buyer.info': 'Информация о заказчике',
        'tender.buyer.name': 'Название:',
        'tender.buyer.country': 'Страна заказчика:',
        'tender.performance.country': 'Страна выполнения:',
        'tender.description': 'Описание',
        'tender.full.info': 'Полная информация:',
        'tender.full.info.text': 'Нажмите "Открыть на TED" или "Скачать PDF" для просмотра всех деталей тендера (CPV коды, полная стоимость, все требования, критерии оценки и т.д.)',
        'tender.open.ted': 'Открыть на TED',
        'tender.download.pdf': 'Скачать PDF',
        'tender.pdf.languages': 'PDF на других языках',
        'tender.not.specified': 'Не указано',
        'tender.not.available': 'Не указана',

        // Subscriptions
        'subscriptions.title': 'Ваши подписки',
        'subscriptions.add': '+ Добавить новую подписку',
        'subscriptions.create': 'Создать новую подписку',
        'subscriptions.name': 'Название подписки',
        'subscriptions.name.placeholder': 'например, IT проекты в Германии',
        'subscriptions.active': 'Активна',
        'subscriptions.inactive': 'Неактивна',
        'subscriptions.notifications': 'Notifications:',
        'subscriptions.email': 'Email',
        'subscriptions.telegram': 'Telegram',
        'subscriptions.activate': 'Активировать',
        'subscriptions.deactivate': 'Деактивировать',
        'subscriptions.edit': 'Редактировать',
        'subscriptions.delete': 'Удалить',
        'subscriptions.cancel': 'Отмена',
        'subscriptions.save': 'Сохранить изменения',
        'subscriptions.create.button': 'Создать подписку',
        'subscriptions.send_now': 'Отправить сейчас',
        'subscriptions.delivery': 'Настройки доставки',
        'subscriptions.delivery.label': 'Доставка',
        'subscriptions.delivery.time': 'Время',
        'subscriptions.delivery.tz': 'Часовой пояс',
        'subscriptions.delivery.recipient': 'Получатель',

        // Admin
        'admin.title': 'Панель администратора',
        'admin.stats.loading': 'Загрузка статистики...',
        'admin.users.total': 'Всего пользователей',
        'admin.subscriptions.active': 'Активных подписок',
        'admin.subscriptions.email': 'Email уведомления',
        'admin.subscriptions.telegram': 'Telegram уведомления',

        // Admin - Email Settings
        'admin.email.title': 'Настройка почты для отправки уведомлений',
        'admin.email.description': 'Настройте SMTP-сервер для отправки email уведомлений пользователям',
        'admin.email.status': 'Загрузка настроек...',
        'admin.email.configured': 'Почта настроена',
        'admin.email.not.configured': 'Почта не настроена',
        'admin.email.no.notifications': 'Уведомления пользователям не будут отправляться',
        'admin.email.smtp.server': 'SMTP Сервер',
        'admin.email.smtp.port': 'SMTP Порт',
        'admin.email.from': 'Email отправителя',
        'admin.email.password': 'Пароль приложения',
        'admin.email.sender.name': 'Имя отправителя',
        'admin.email.sender.name.description': 'Название, которое увидят получатели',
        'admin.email.save': 'Сохранить настройки',
        'admin.email.saved': 'Настройки почты сохранены успешно!',

        // Admin - Users
        'admin.users.title': 'Управление пользователями',
        'admin.users.create': '+ Создать нового пользователя',
        'admin.users.loading': 'Загрузка пользователей...',
        'admin.users.table.username': 'Имя пользователя',
        'admin.users.table.email': 'Email',
        'admin.users.table.company': 'Компания',
        'admin.users.table.subscriptions': 'Подписки',
        'admin.users.table.role': 'Роль',
        'admin.users.table.status': 'Статус',
        'admin.users.table.actions': 'Действия',
        'admin.users.role.admin': 'Admin',
        'admin.users.role.user': 'User',
        'admin.users.status.active': 'Активен',
        'admin.users.status.inactive': 'Неактивен',
        'admin.users.edit': 'Изменить',
        'admin.users.delete': 'Удалить',

        // Admin - Notifications
        'admin.notifications.title': 'Управление уведомлениями',
        'admin.notifications.description': 'Отправьте email уведомления пользователям об их подписках',
        'admin.notifications.send.all': 'Отправить уведомления всем',
        'admin.notifications.send.test': 'Отправить тестовое письмо',
        'admin.notifications.sending': 'Отправка уведомлений...',
        'admin.notifications.sent': 'Уведомления отправлены!',
        'admin.notifications.total.sent': 'Всего отправлено:',
        'admin.notifications.errors': 'Ошибок:',

        // Date ranges
        'date.all': 'Все даты',
        'date.today': 'Сегодня',
        'date.week': 'Последние 7 дней',
        'date.month': 'Последние 30 дней',
        'date.quarter': 'Последние 90 дней',

        // Value ranges
        'value.up.to.50k': 'До €50,000',
        'value.50k.500k': '€50,000 - €500,000',
        'value.500k.5m': '€500,000 - €5M',
        'value.over.5m': 'Свыше €5M',

        // Common
        'common.loading': 'Загрузка...',
        'common.error': 'Ошибка',
        'common.success': 'Успешно',
        'common.save': 'Сохранить',
        'common.cancel': 'Отмена',
        'common.close': 'Закрыть',
        'common.delete': 'Удалить',
        'common.edit': 'Редактировать',
        'common.create': 'Создать',
        'common.search': 'Поиск',
        'common.filter': 'Фильтр',
        'common.required': 'обязательно',
        'common.optional': 'необязательно',

        // Countries
        'country.AUT': 'Австрия',
        'country.BEL': 'Бельгия',
        'country.BGR': 'Болгария',
        'country.HRV': 'Хорватия',
        'country.CYP': 'Кипр',
        'country.CZE': 'Чехия',
        'country.DNK': 'Дания',
        'country.EST': 'Эстония',
        'country.FIN': 'Финляндия',
        'country.FRA': 'Франция',
        'country.DEU': 'Германия',
        'country.GRC': 'Греция',
        'country.HUN': 'Венгрия',
        'country.IRL': 'Ирландия',
        'country.ITA': 'Италия',
        'country.LVA': 'Латвия',
        'country.LTU': 'Литва',
        'country.LUX': 'Люксембург',
        'country.MLT': 'Мальта',
        'country.NLD': 'Нидерланды',
        'country.POL': 'Польша',
        'country.PRT': 'Португалия',
        'country.ROU': 'Румыния',
        'country.SVK': 'Словакия',
        'country.SVN': 'Словения',
        'country.ESP': 'Испания',
        'country.SWE': 'Швеция',

        // CPV Categories
        'cpv.45000000': 'Строительные работы',
        'cpv.48000000': 'Программное обеспечение и информационные системы',
        'cpv.71000000': 'Архитектурные, строительные, инженерные услуги',
        'cpv.72000000': 'IT-услуги: консалтинг, разработка, Интернет',
        'cpv.73000000': 'Научно-исследовательские услуги',
        'cpv.79000000': 'Бизнес-услуги',
        'cpv.80000000': 'Образование и обучение',
        'cpv.85000000': 'Здравоохранение и социальные услуги',
        'cpv.90000000': 'Канализация, вывоз мусора, уборка',
        'cpv.39000000': 'Мебель, бытовая техника',
        'cpv.03000000': 'Сельхозпродукция и продукция животноводства',
        'cpv.09000000': 'Нефтепродукты, топливо, электроэнергия',
        'cpv.15000000': 'Продукты питания, напитки, табачные изделия',
        'cpv.22000000': 'Печатная продукция и сопутствующие услуги',
        'cpv.24000000': 'Химическая продукция',
        'cpv.30000000': 'Офисные и компьютерные принадлежности',
        'cpv.31000000': 'Электрические машины, оборудование и сопутствующие',
        'cpv.33000000': 'Медицинское оборудование и лекарства',
        'cpv.34000000': 'Транспортные средства и вспомогательное оборудование',
        'cpv.38000000': 'Лабораторное, оптическое и точное оборудование',
        'cpv.50000000': 'Ремонт и техническое обслуживание',
        'cpv.60000000': 'Транспортные услуги',
        'cpv.66000000': 'Финансовые и страховые услуги',
        'cpv.92000000': 'Культура, спорт и развлечения',
        'cpv.35000000': 'Оборона и безопасность (оборудование)',
        'cpv.75000000': 'Административные, социальные и общественные услуги',
        'cpv.77000000': 'Сельскохозяйственные, лесные, садовые услуги',
        'cpv.90900000': 'Услуги по уборке',
        'cpv.group.goods': 'Товары',
        'cpv.group.services': 'Услуги',
        'cpv.group.works': 'Работы',
        'cpv.group.rd': 'R&D',

        // Notice Types
        'notice.contract': 'Извещение о контракте',
        'notice.prior': 'Предварительное извещение',
        'notice.award': 'Извещение о заключении контракта',
        'notice.competition': 'Конкурс дизайна',

        // Procurement Types
        'proc.works': 'Работы',
        'proc.supplies': 'Поставки',
        'proc.services': 'Услуги',

        // Deadline ranges
        'deadline.all': 'Все дедлайны',
        'deadline.week': 'Следующие 7 дней',
        'deadline.month': 'Следующие 30 дней',
        'deadline.quarter': 'Следующие 90 дней',

        // Subscription form labels
        'sub.countries': 'Страны (3-буквенные ISO коды)',
        'sub.countries.placeholder': 'DEU, FRA, ITA (через запятую)',
        'sub.countries.hint': 'Примеры: DEU (Германия), FRA (Франция), ITA (Италия)',
        'sub.cpv': 'CPV коды',
        'sub.cpv.placeholder': '48000000, 72000000 (через запятую)',
        'sub.cpv.hint': '48000000 (ПО), 72000000 (IT услуги)',
        'sub.keywords.include': 'Ключевые слова (включить)',
        'sub.keywords.include.placeholder': 'software, cloud, development',
        'sub.keywords.exclude': 'Исключить ключевые слова',
        'sub.keywords.exclude.placeholder': 'maintenance, support',
        'sub.min.value': 'Минимальная стоимость (EUR)',
        'sub.max.value': 'Максимальная стоимость (EUR)',
        'sub.date.from': 'Дата публикации от',
        'sub.date.to': 'Дата публикации до',
        'sub.notify.email': 'Email уведомления',
        'sub.notify.telegram': 'Telegram уведомления',
        'sub.telegram.chat': 'Telegram Chat ID',

        // Subscription card labels
        'sub.card.countries': 'Страны:',
        'sub.card.cpv': 'CPV коды:',
        'sub.card.keywords': 'Ключевые слова:',
        'sub.card.exclude': 'Исключить ключевые слова:',
        'sub.card.dates': 'Период дат:',
        'sub.card.value': 'Стоимость:',
        'sub.card.any': 'Любая',
        'sub.pause': 'Приостановить',
        'sub.activate': 'Активировать',

        // Search description
        'search.description': 'Выполните поиск тендеров по вашим критериям',

        // Footer
        'footer.text': 'TED Мониторинг Тендеров | Мониторинг европейских тендеров 24/7',

        // Messages
        'msg.no.subscriptions': 'Подписок пока нет. Создайте подписку, чтобы начать мониторинг!',
        'msg.subscription.created': 'Подписка успешно создана!',
        'msg.subscription.deleted': 'Подписка успешно удалена!',
        'msg.confirm.delete': 'Вы уверены, что хотите удалить эту подписку?',
        'msg.user.created': 'Пользователь успешно создан!',
        'msg.user.updated': 'Пользователь успешно обновлен!',
        'msg.user.deleted': 'Пользователь удален',
        'msg.confirm.delete.user': 'Вы уверены, что хотите удалить этого пользователя? Это действие необратимо!',
    },

    en: {
        // Header
        'app.title': 'TED Tender Monitoring',
        'app.subtitle': 'European tender monitoring with customizable filters',

        // Navigation
        'nav.search': 'Search',
        'nav.subscriptions': 'My Subscriptions',
        'nav.settings': 'My Settings',
        'nav.admin': 'Admin',

        // Auth
        'auth.login': 'Login',
        'auth.register': 'Register',
        'auth.username': 'Username',
        'auth.email': 'Email',
        'auth.password': 'Password',
        'auth.password.min': 'Password (min. 6 characters)',
        'auth.company': 'Company name (optional)',
        'auth.button.login': 'Sign In',
        'auth.button.register': 'Sign Up',
        'auth.logout': 'Logout',
        'auth.success.registration': 'Registration successful! Please log in now.',

        // Search
        'search.title': 'Search Tenders',
        'search.countries': 'Countries',
        'search.cpv': 'CPV Categories',
        'search.notice.type': 'Notice Type',
        'search.procurement.type': 'Procurement Type',
        'search.procurement.level': 'Procurement Level',
        'search.participation.format': 'Participation Format',
        'search.documentation.language': 'Documentation Language',
        'search.nature.of.contract': 'Nature of Contract',
        'level.all': 'All',
        'level.national': 'National',
        'level.regional': 'Regional/Municipal',
        'level.private': 'Private Companies',
        'participation.solo': 'Solo Participation',
        'participation.consortium': 'Consortium',
        'participation.subcontract': 'Subcontract',
        'nature.goods': 'Supplies',
        'nature.services': 'Services',
        'nature.works': 'Works',
        'nature.rd': 'R&D',
        'search.value': 'Estimated Value (EUR)',
        'search.value.from': 'From',
        'search.value.to': 'To',
        'search.value.no.limit': 'No limit',
        'search.date.publication': 'Publication Date',
        'search.deadline': 'Submission Deadline',
        'search.keywords': 'Keywords',
        'search.keywords.include': 'Include words (comma separated)',
        'search.keywords.exclude': 'Exclude words (comma separated)',
        'search.button.search': 'Search Tenders',
        'search.button.export': 'Export All to Excel',
        'search.button.save': 'Save as Subscription',
        'search.button.clear': 'Clear All Filters',
        'search.loading': 'Searching for tenders...',
        'search.no.results': 'No tenders found matching your criteria.',

        // Sort
        'sort.label': 'Sort by publication date:',
        'sort.newest': 'Newest first',
        'sort.oldest': 'Oldest first',

        // Results
        'results.title': 'Search Results',
        'results.total': 'Total found:',
        'results.tenders': 'tenders',
        'results.sorted': 'sorted',
        'results.shown': 'Showing:',
        'results.page': 'page',
        'results.of': 'of',
        'results.load.more': 'Click "Load More" to view next results',
        'results.load.more.button': 'Load More',
        'results.load.more.100': 'Load 100 More Results',
        'results.no.more': 'No more results',

        // Settings
        'settings.title': 'My Settings',
        'settings.subtitle': 'Configure how you receive digests and files',
        'settings.delivery.title': 'Delivery',
        'settings.email.enabled': 'Send to Email',
        'settings.telegram.enabled': 'Send to Telegram',
        'settings.time': 'Time (HH:MM)',
        'settings.timezone': 'Timezone',

        // Tender card
        'tender.notice.id': 'Notice ID:',
        'tender.type': 'Type:',
        'tender.type.competition': 'Competition',
        'tender.type.result': 'Result',
        'tender.publication.date': 'Publication Date:',
        'tender.deadline': 'Submission Deadline:',
        'tender.budget': 'Budget:',
        'tender.buyer.info': 'Buyer Information',
        'tender.buyer.name': 'Name:',
        'tender.buyer.country': 'Buyer Country:',
        'tender.performance.country': 'Performance Country:',
        'tender.description': 'Description',
        'tender.full.info': 'Full Information:',
        'tender.full.info.text': 'Click "Open on TED" or "Download PDF" to view all tender details (CPV codes, full value, requirements, evaluation criteria, etc.)',
        'tender.open.ted': 'Open on TED',
        'tender.download.pdf': 'Download PDF',
        'tender.pdf.languages': 'PDF in Other Languages',
        'tender.not.specified': 'Not specified',
        'tender.not.available': 'Not available',

        // Subscriptions
        'subscriptions.title': 'Your Subscriptions',
        'subscriptions.add': '+ Add New Subscription',
        'subscriptions.create': 'Create New Subscription',
        'subscriptions.name': 'Subscription Name',
        'subscriptions.name.placeholder': 'e.g., IT projects in Germany',
        'subscriptions.active': 'Active',
        'subscriptions.inactive': 'Inactive',
        'subscriptions.notifications': 'Notifications:',
        'subscriptions.email': 'Email',
        'subscriptions.telegram': 'Telegram',
        'subscriptions.activate': 'Activate',
        'subscriptions.deactivate': 'Deactivate',
        'subscriptions.edit': 'Edit',
        'subscriptions.delete': 'Delete',
        'subscriptions.cancel': 'Cancel',
        'subscriptions.save': 'Save Changes',
        'subscriptions.create.button': 'Create Subscription',
        'subscriptions.send_now': 'Send Now',
        'subscriptions.delivery': 'Delivery Settings',
        'subscriptions.delivery.label': 'Delivery',
        'subscriptions.delivery.time': 'Time',
        'subscriptions.delivery.tz': 'Timezone',
        'subscriptions.delivery.recipient': 'Recipient',

        // Admin
        'admin.title': 'Admin Panel',
        'admin.stats.loading': 'Loading statistics...',
        'admin.users.total': 'Total Users',
        'admin.subscriptions.active': 'Active Subscriptions',
        'admin.subscriptions.email': 'Email Notifications',
        'admin.subscriptions.telegram': 'Telegram Notifications',

        // Admin - Email Settings
        'admin.email.title': 'Email Settings for Notifications',
        'admin.email.description': 'Configure SMTP server to send email notifications to users',
        'admin.email.status': 'Loading settings...',
        'admin.email.configured': 'Email configured',
        'admin.email.not.configured': 'Email not configured',
        'admin.email.no.notifications': 'Notifications will not be sent to users',
        'admin.email.smtp.server': 'SMTP Server',
        'admin.email.smtp.port': 'SMTP Port',
        'admin.email.from': 'Sender Email',
        'admin.email.password': 'App Password',
        'admin.email.sender.name': 'Sender Name',
        'admin.email.sender.name.description': 'Name that recipients will see',
        'admin.email.save': 'Save Settings',
        'admin.email.saved': 'Email settings saved successfully!',

        // Admin - Users
        'admin.users.title': 'User Management',
        'admin.users.create': '+ Create New User',
        'admin.users.loading': 'Loading users...',
        'admin.users.table.username': 'Username',
        'admin.users.table.email': 'Email',
        'admin.users.table.company': 'Company',
        'admin.users.table.subscriptions': 'Subscriptions',
        'admin.users.table.role': 'Role',
        'admin.users.table.status': 'Status',
        'admin.users.table.actions': 'Actions',
        'admin.users.role.admin': 'Admin',
        'admin.users.role.user': 'User',
        'admin.users.status.active': 'Active',
        'admin.users.status.inactive': 'Inactive',
        'admin.users.edit': 'Edit',
        'admin.users.delete': 'Delete',

        // Admin - Notifications
        'admin.notifications.title': 'Notification Management',
        'admin.notifications.description': 'Send email notifications to users about their subscriptions',
        'admin.notifications.send.all': 'Send Notifications to All',
        'admin.notifications.send.test': 'Send Test Email',
        'admin.notifications.sending': 'Sending notifications...',
        'admin.notifications.sent': 'Notifications sent!',
        'admin.notifications.total.sent': 'Total sent:',
        'admin.notifications.errors': 'Errors:',

        // Date ranges
        'date.all': 'All dates',
        'date.today': 'Today',
        'date.week': 'Last 7 days',
        'date.month': 'Last 30 days',
        'date.quarter': 'Last 90 days',

        // Value ranges
        'value.up.to.50k': 'Up to €50,000',
        'value.50k.500k': '€50,000 - €500,000',
        'value.500k.5m': '€500,000 - €5M',
        'value.over.5m': 'Over €5M',

        // Common
        'common.loading': 'Loading...',
        'common.error': 'Error',
        'common.success': 'Success',
        'common.save': 'Save',
        'common.cancel': 'Cancel',
        'common.close': 'Close',
        'common.delete': 'Delete',
        'common.edit': 'Edit',
        'common.create': 'Create',
        'common.search': 'Search',
        'common.filter': 'Filter',
        'common.required': 'required',
        'common.optional': 'optional',

        // Countries
        'country.AUT': 'Austria',
        'country.BEL': 'Belgium',
        'country.BGR': 'Bulgaria',
        'country.HRV': 'Croatia',
        'country.CYP': 'Cyprus',
        'country.CZE': 'Czech Republic',
        'country.DNK': 'Denmark',
        'country.EST': 'Estonia',
        'country.FIN': 'Finland',
        'country.FRA': 'France',
        'country.DEU': 'Germany',
        'country.GRC': 'Greece',
        'country.HUN': 'Hungary',
        'country.IRL': 'Ireland',
        'country.ITA': 'Italy',
        'country.LVA': 'Latvia',
        'country.LTU': 'Lithuania',
        'country.LUX': 'Luxembourg',
        'country.MLT': 'Malta',
        'country.NLD': 'Netherlands',
        'country.POL': 'Poland',
        'country.PRT': 'Portugal',
        'country.ROU': 'Romania',
        'country.SVK': 'Slovakia',
        'country.SVN': 'Slovenia',
        'country.ESP': 'Spain',
        'country.SWE': 'Sweden',

        // CPV Categories
        'cpv.45000000': 'Construction works',
        'cpv.48000000': 'Software and information systems',
        'cpv.71000000': 'Architectural, construction, engineering services',
        'cpv.72000000': 'IT services: consulting, development, Internet',
        'cpv.73000000': 'Research services',
        'cpv.79000000': 'Business services',
        'cpv.80000000': 'Education and training',
        'cpv.85000000': 'Health and social services',
        'cpv.90000000': 'Sewage, waste disposal, cleaning',
        'cpv.39000000': 'Furniture, household appliances',
        'cpv.03000000': 'Agricultural and livestock products',
        'cpv.09000000': 'Petroleum products, fuel, electricity',
        'cpv.15000000': 'Food, beverages, tobacco',
        'cpv.22000000': 'Printed matter and related services',
        'cpv.24000000': 'Chemical products',
        'cpv.30000000': 'Office and computer supplies',
        'cpv.31000000': 'Electrical machinery, equipment and related',
        'cpv.33000000': 'Medical equipment and pharmaceuticals',
        'cpv.34000000': 'Transport equipment and auxiliary products',
        'cpv.38000000': 'Laboratory, optical and precision equipment',
        'cpv.50000000': 'Repair and maintenance services',
        'cpv.60000000': 'Transport services',
        'cpv.66000000': 'Financial and insurance services',
        'cpv.92000000': 'Culture, sports and recreation',
        'cpv.35000000': 'Defence and security equipment',
        'cpv.75000000': 'Administrative, social and community services',
        'cpv.77000000': 'Agricultural, forestry, horticultural services',
        'cpv.90900000': 'Cleaning services',
        'cpv.group.goods': 'Goods',
        'cpv.group.services': 'Services',
        'cpv.group.works': 'Works',
        'cpv.group.rd': 'R&D',

        // Notice Types
        'notice.contract': 'Contract notice',
        'notice.prior': 'Prior information notice',
        'notice.award': 'Contract award notice',
        'notice.competition': 'Design contest',

        // Procurement Types
        'proc.works': 'Works',
        'proc.supplies': 'Supplies',
        'proc.services': 'Services',

        // Deadline ranges
        'deadline.all': 'All deadlines',
        'deadline.week': 'Next 7 days',
        'deadline.month': 'Next 30 days',
        'deadline.quarter': 'Next 90 days',

        // Subscription form labels
        'sub.countries': 'Countries (3-letter ISO codes)',
        'sub.countries.placeholder': 'DEU, FRA, ITA (comma separated)',
        'sub.countries.hint': 'Examples: DEU (Germany), FRA (France), ITA (Italy)',
        'sub.cpv': 'CPV Codes',
        'sub.cpv.placeholder': '48000000, 72000000 (comma separated)',
        'sub.cpv.hint': '48000000 (Software), 72000000 (IT services)',
        'sub.keywords.include': 'Include keywords',
        'sub.keywords.include.placeholder': 'software, cloud, development',
        'sub.keywords.exclude': 'Exclude keywords',
        'sub.keywords.exclude.placeholder': 'maintenance, support',
        'sub.min.value': 'Minimum value (EUR)',
        'sub.max.value': 'Maximum value (EUR)',
        'sub.date.from': 'Publication date from',
        'sub.date.to': 'Publication date to',
        'sub.notify.email': 'Email notifications',
        'sub.notify.telegram': 'Telegram notifications',
        'sub.telegram.chat': 'Telegram Chat ID',

        // Subscription card labels
        'sub.card.countries': 'Countries:',
        'sub.card.cpv': 'CPV Codes:',
        'sub.card.keywords': 'Keywords:',
        'sub.card.exclude': 'Exclude Keywords:',
        'sub.card.dates': 'Date Range:',
        'sub.card.value': 'Value Range:',
        'sub.card.any': 'Any',
        'sub.pause': 'Pause',
        'sub.activate': 'Activate',

        // Search description
        'search.description': 'Search for tenders based on your criteria',

        // Footer
        'footer.text': 'TED Tender Monitoring | European tender monitoring 24/7',

        // Messages
        'msg.no.subscriptions': 'No subscriptions yet. Create one to start monitoring!',
        'msg.subscription.created': 'Subscription created successfully!',
        'msg.subscription.deleted': 'Subscription deleted successfully!',
        'msg.confirm.delete': 'Are you sure you want to delete this subscription?',
        'msg.user.created': 'User created successfully!',
        'msg.user.updated': 'User updated successfully!',
        'msg.user.deleted': 'User deleted successfully!',
        'msg.confirm.delete.user': 'Are you sure you want to delete this user? This action is irreversible!',
    }
};

// i18n functions
let currentLanguage = 'en';

// Detect browser language
function detectBrowserLanguage() {
    const browserLang = navigator.language || navigator.userLanguage;
    // Check if language starts with 'en' or 'ru'
    if (browserLang.startsWith('en')) {
        return 'en';
    } else if (browserLang.startsWith('ru')) {
        return 'ru';
    }
    // Default to English
    return 'en';
}

// Get translation
function t(key, lang = currentLanguage) {
    return translations[lang][key] || key;
}

// Initialize language
function initLanguage() {
    // Check localStorage first
    const savedLang = localStorage.getItem('language');
    if (savedLang && (savedLang === 'ru' || savedLang === 'en')) {
        currentLanguage = savedLang;
    } else {
        // Auto-detect from browser
        currentLanguage = detectBrowserLanguage();
        localStorage.setItem('language', currentLanguage);
    }

    // Update language selector if exists
    const langSelector = document.getElementById('language-selector');
    if (langSelector) {
        langSelector.value = currentLanguage;
    }

    // Apply translations
    applyTranslations();
}

// Apply translations to page
function applyTranslations() {
    // Translate all elements with data-i18n attribute
    document.querySelectorAll('[data-i18n]').forEach(element => {
        const key = element.getAttribute('data-i18n');
        element.textContent = t(key);
    });

    // Translate all elements with data-i18n-placeholder attribute
    document.querySelectorAll('[data-i18n-placeholder]').forEach(element => {
        const key = element.getAttribute('data-i18n-placeholder');
        element.placeholder = t(key);
    });

    // Translate all elements with data-i18n-title attribute
    document.querySelectorAll('[data-i18n-title]').forEach(element => {
        const key = element.getAttribute('data-i18n-title');
        element.title = t(key);
    });
}

// Change language
function changeLanguage(lang) {
    if (lang !== 'ru' && lang !== 'en') {
        console.error('Unsupported language:', lang);
        return;
    }

    currentLanguage = lang;
    localStorage.setItem('language', lang);

    // Update language selector
    const langSelector = document.getElementById('language-selector');
    if (langSelector) {
        langSelector.value = lang;
    }

    // Apply translations
    applyTranslations();

    // Re-render dynamic content if search results are visible
    if (allSearchResults && allSearchResults.length > 0) {
        const result = {
            results: allSearchResults,
            total: allSearchResults.length,
            page: currentPage,
            total_pages: Math.ceil(allSearchResults.length / 100)
        };
        renderSearchResults(result, false);
    }
}

// Initialize on DOM ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initLanguage);
} else {
    initLanguage();
}
