#!/usr/bin/env python3
"""
TED Tender Monitor - Главный модуль
Автоматический мониторинг новых тендеров на платформе TED
"""

import sys
import time
import logging
import argparse
from datetime import datetime
from typing import List, Dict

from ted_parser import TEDParser
from database import TenderDatabase
from notifications import NotificationService

logger = logging.getLogger(__name__)


class TenderMonitor:
    """Основной класс для мониторинга тендеров"""

    def __init__(self, config_path: str = 'config.json'):
        """
        Инициализация монитора

        Args:
            config_path: путь к файлу конфигурации
        """
        self.parser = TEDParser(config_path)
        self.db = TenderDatabase()
        self.notifier = NotificationService(self.parser.config)
        self.config = self.parser.config

    def check_new_tenders(self) -> int:
        """
        Проверка новых тендеров

        Returns:
            Количество найденных новых тендеров
        """
        logger.info("=" * 70)
        logger.info(f"Начало проверки новых тендеров: {datetime.now()}")
        logger.info("=" * 70)

        try:
            # Получаем тендеры из API
            max_pages = 5  # Можно сделать настраиваемым
            all_tenders = self.parser.get_all_notices(max_pages=max_pages)

            if not all_tenders:
                logger.info("Не получено тендеров из API")
                return 0

            # Фильтруем только новые тендеры
            new_tenders = []
            for tender in all_tenders:
                notice_id = tender.get('ND', tender.get('id', str(tender)))

                if not self.db.tender_exists(notice_id):
                    # Добавляем в базу
                    if self.db.add_tender(tender):
                        new_tenders.append(tender)

            logger.info(f"Найдено новых тендеров: {len(new_tenders)}")

            # Отправляем уведомления
            if new_tenders:
                self.notifier.send_notifications(new_tenders)

                # Отмечаем как обработанные
                for tender in new_tenders:
                    notice_id = tender.get('ND', tender.get('id', str(tender)))
                    self.db.mark_as_notified(notice_id)

            return len(new_tenders)

        except Exception as e:
            logger.error(f"Ошибка при проверке тендеров: {e}", exc_info=True)
            return 0

    def run_once(self):
        """Однократная проверка тендеров"""
        logger.info("Режим: однократная проверка")
        count = self.check_new_tenders()
        stats = self.db.get_statistics()

        print("\n" + "=" * 70)
        print("  СТАТИСТИКА")
        print("=" * 70)
        print(f"  Новых тендеров найдено: {count}")
        print(f"  Всего в базе: {stats['total']}")
        print(f"  Необработанных: {stats['new']}")
        print(f"  Обработанных: {stats['notified']}")
        print("=" * 70 + "\n")

    def run_continuous(self):
        """Непрерывный мониторинг с интервалами"""
        schedule_config = self.config.get('schedule', {})
        interval_minutes = schedule_config.get('interval_minutes', 60)
        check_on_startup = schedule_config.get('check_on_startup', True)

        logger.info("Режим: непрерывный мониторинг")
        logger.info(f"Интервал проверки: {interval_minutes} минут")

        if check_on_startup:
            logger.info("Запуск начальной проверки")
            self.check_new_tenders()

        try:
            while True:
                logger.info(f"Ожидание {interval_minutes} минут до следующей проверки...")
                time.sleep(interval_minutes * 60)
                self.check_new_tenders()

        except KeyboardInterrupt:
            logger.info("Получен сигнал остановки")
            self.cleanup()
            sys.exit(0)

    def cleanup(self):
        """Очистка ресурсов"""
        logger.info("Очистка ресурсов...")

        # Очистка старых тендеров (по умолчанию старше 90 дней)
        self.db.cleanup_old_tenders(days=90)

        # Вывод финальной статистики
        stats = self.db.get_statistics()
        logger.info(f"Финальная статистика: {stats}")

    def show_statistics(self):
        """Показать статистику из базы данных"""
        stats = self.db.get_statistics()

        print("\n" + "=" * 70)
        print("  СТАТИСТИКА БАЗЫ ДАННЫХ")
        print("=" * 70)
        print(f"  Всего тендеров: {stats['total']}")
        print(f"  Новых (необработанных): {stats['new']}")
        print(f"  Обработанных: {stats['notified']}")
        print(f"  Последнее добавление: {stats['last_added'] or 'N/A'}")
        print("=" * 70 + "\n")

        # Показываем новые тендеры
        new_tenders = self.db.get_new_tenders()
        if new_tenders:
            print(f"\nНовые тендеры ({len(new_tenders)}):\n")
            self.notifier.notify_console(new_tenders[:5])  # Показываем первые 5


def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(
        description='TED Tender Monitor - мониторинг европейских тендеров',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры использования:

  # Однократная проверка
  python main.py --once

  # Непрерывный мониторинг
  python main.py --continuous

  # Показать статистику
  python main.py --stats

  # Использовать другой конфиг
  python main.py --config my_config.json --once
        """
    )

    parser.add_argument(
        '--config',
        default='config.json',
        help='Путь к файлу конфигурации (по умолчанию: config.json)'
    )

    parser.add_argument(
        '--once',
        action='store_true',
        help='Однократная проверка тендеров'
    )

    parser.add_argument(
        '--continuous',
        action='store_true',
        help='Непрерывный мониторинг с интервалами'
    )

    parser.add_argument(
        '--stats',
        action='store_true',
        help='Показать статистику из базы данных'
    )

    parser.add_argument(
        '--cleanup',
        action='store_true',
        help='Очистить старые записи из базы данных'
    )

    args = parser.parse_args()

    # Создаем монитор
    try:
        monitor = TenderMonitor(args.config)
    except Exception as e:
        print(f"Ошибка при инициализации: {e}")
        print("\nПроверьте наличие файла конфигурации config.json")
        print("Создайте его на основе config.example.json")
        sys.exit(1)

    # Выполняем команду
    if args.stats:
        monitor.show_statistics()
    elif args.cleanup:
        monitor.cleanup()
    elif args.continuous:
        monitor.run_continuous()
    elif args.once:
        monitor.run_once()
    else:
        # По умолчанию - однократная проверка
        print("Используйте --help для просмотра доступных опций")
        print("Запуск однократной проверки...\n")
        monitor.run_once()


if __name__ == "__main__":
    main()
