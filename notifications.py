"""
Модуль для отправки уведомлений о новых тендерах
Поддерживает: консоль, email, Telegram
"""

import json
import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, List
import os
from dotenv import load_dotenv

# Загрузка переменных окружения
load_dotenv()

logger = logging.getLogger(__name__)


class NotificationService:
    """Сервис для отправки уведомлений"""

    def __init__(self, config: Dict):
        """
        Инициализация сервиса уведомлений

        Args:
            config: конфигурация уведомлений
        """
        self.config = config
        self.notifications_config = config.get('notifications', {})

    def format_tender_message(self, tender: Dict) -> str:
        """
        Форматирование информации о тендере для отправки

        Args:
            tender: данные тендера

        Returns:
            Отформатированное сообщение
        """
        # Извлекаем основные поля
        notice_id = tender.get('ND', tender.get('id', 'N/A'))
        title = tender.get('TI', tender.get('title', 'Без названия'))
        pub_date = tender.get('PD', 'N/A')
        country = tender.get('CY', 'N/A')
        cpv = tender.get('PC', 'N/A')
        deadline = tender.get('TD', 'N/A')

        # Формируем ссылку на тендер
        ted_url = f"https://ted.europa.eu/udl?uri=TED:NOTICE:{notice_id}"

        message = f"""
╔══════════════════════════════════════════════════════════════╗
║              НОВЫЙ ТЕНДЕР НА TED                             ║
╚══════════════════════════════════════════════════════════════╝

📋 ID: {notice_id}
📌 Название: {title}
📅 Дата публикации: {pub_date}
🌍 Страна: {country}
🏷️  CPV код: {cpv}
⏰ Дедлайн: {deadline}

🔗 Ссылка: {ted_url}

{'─' * 64}
"""
        return message

    def notify_console(self, tenders: List[Dict]):
        """
        Вывод уведомлений в консоль

        Args:
            tenders: список новых тендеров
        """
        if not tenders:
            logger.info("Новых тендеров нет")
            return

        print("\n" + "=" * 70)
        print(f"  НАЙДЕНО НОВЫХ ТЕНДЕРОВ: {len(tenders)}")
        print("=" * 70)

        for tender in tenders:
            print(self.format_tender_message(tender))

        logger.info(f"Выведено {len(tenders)} тендеров в консоль")

    def notify_email(self, tenders: List[Dict]):
        """
        Отправка уведомлений по email

        Args:
            tenders: список новых тендеров
        """
        if not tenders:
            return

        email_config = self.notifications_config.get('email', {})
        if not email_config.get('enabled'):
            logger.debug("Email уведомления отключены")
            return

        try:
            # Получаем настройки из env или config
            smtp_server = os.getenv('SMTP_SERVER', email_config.get('smtp_server'))
            smtp_port = int(os.getenv('SMTP_PORT', email_config.get('smtp_port', 587)))
            from_email = os.getenv('EMAIL_FROM', email_config.get('from_email'))
            to_email = os.getenv('EMAIL_TO', email_config.get('to_email'))
            password = os.getenv('EMAIL_PASSWORD', email_config.get('password'))

            if not all([smtp_server, from_email, to_email, password]):
                logger.warning("Email настройки не полные, пропускаем отправку")
                return

            # Создаем сообщение
            msg = MIMEMultipart()
            msg['From'] = from_email
            msg['To'] = to_email
            msg['Subject'] = f'TED Parser: Найдено {len(tenders)} новых тендеров'

            # Формируем текст письма
            body = f"Найдено {len(tenders)} новых тендеров, соответствующих вашим критериям:\n\n"
            for tender in tenders:
                body += self.format_tender_message(tender)
                body += "\n" + "=" * 70 + "\n"

            msg.attach(MIMEText(body, 'plain', 'utf-8'))

            # Отправляем письмо
            server = smtplib.SMTP(smtp_server, smtp_port)
            server.starttls()
            server.login(from_email, password)
            server.send_message(msg)
            server.quit()

            logger.info(f"Email отправлен на {to_email} с {len(tenders)} тендерами")

        except Exception as e:
            logger.error(f"Ошибка при отправке email: {e}")

    def notify_telegram(self, tenders: List[Dict]):
        """
        Отправка уведомлений в Telegram

        Args:
            tenders: список новых тендеров
        """
        if not tenders:
            return

        telegram_config = self.notifications_config.get('telegram', {})
        if not telegram_config.get('enabled'):
            logger.debug("Telegram уведомления отключены")
            return

        try:
            import requests

            bot_token = os.getenv('TELEGRAM_BOT_TOKEN', telegram_config.get('bot_token'))
            chat_id = os.getenv('TELEGRAM_CHAT_ID', telegram_config.get('chat_id'))

            if not bot_token or not chat_id:
                logger.warning("Telegram настройки не полные, пропускаем отправку")
                return

            url = f"https://api.telegram.org/bot{bot_token}/sendMessage"

            # Отправляем каждый тендер отдельным сообщением
            for tender in tenders:
                message = self.format_tender_message(tender)

                # Telegram имеет ограничение на длину сообщения (4096 символов)
                if len(message) > 4096:
                    message = message[:4090] + "\n..."

                payload = {
                    'chat_id': chat_id,
                    'text': message,
                    'parse_mode': 'HTML',
                    'disable_web_page_preview': False
                }

                response = requests.post(url, json=payload)
                response.raise_for_status()

            logger.info(f"Отправлено {len(tenders)} сообщений в Telegram")

        except ImportError:
            logger.error("Для Telegram уведомлений требуется библиотека requests")
        except Exception as e:
            logger.error(f"Ошибка при отправке в Telegram: {e}")

    def send_notifications(self, tenders: List[Dict]):
        """
        Отправка уведомлений всеми настроенными способами

        Args:
            tenders: список новых тендеров
        """
        if not self.notifications_config.get('enabled'):
            logger.info("Уведомления отключены в конфигурации")
            return

        if not tenders:
            logger.info("Нет новых тендеров для отправки")
            return

        logger.info(f"Отправка уведомлений о {len(tenders)} тендерах")

        # Определяем тип уведомлений
        notification_type = self.notifications_config.get('type', 'console')

        if notification_type == 'console' or notification_type == 'all':
            self.notify_console(tenders)

        if notification_type == 'email' or notification_type == 'all':
            self.notify_email(tenders)

        if notification_type == 'telegram' or notification_type == 'all':
            self.notify_telegram(tenders)


if __name__ == "__main__":
    # Пример использования
    test_config = {
        'notifications': {
            'enabled': True,
            'type': 'console'
        }
    }

    test_tender = {
        'ND': '123456-2024',
        'TI': 'Тестовый тендер на поставку оборудования',
        'PD': '2024-11-29',
        'CY': 'DE',
        'PC': '45000000',
        'TD': '2024-12-15'
    }

    notifier = NotificationService(test_config)
    notifier.send_notifications([test_tender])
