"""
Модуль для работы с базой данных
Отслеживает уже просмотренные тендеры
"""

import sqlite3
import json
import logging
from typing import List, Dict, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class TenderDatabase:
    """Класс для работы с базой данных тендеров"""

    def __init__(self, db_path: str = 'tenders.db'):
        """
        Инициализация базы данных

        Args:
            db_path: путь к файлу базы данных
        """
        self.db_path = db_path
        self.conn = None
        self._init_db()

    def _init_db(self):
        """Создание таблиц в базе данных"""
        self.conn = sqlite3.connect(self.db_path)
        cursor = self.conn.cursor()

        # Таблица для хранения тендеров
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tenders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                notice_id TEXT UNIQUE NOT NULL,
                publication_date TEXT,
                title TEXT,
                country TEXT,
                cpv_code TEXT,
                data TEXT,
                first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                notified BOOLEAN DEFAULT 0
            )
        ''')

        # Индекс для быстрого поиска
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_notice_id
            ON tenders(notice_id)
        ''')

        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_notified
            ON tenders(notified)
        ''')

        self.conn.commit()
        logger.info(f"База данных инициализирована: {self.db_path}")

    def tender_exists(self, notice_id: str) -> bool:
        """
        Проверка существования тендера в базе

        Args:
            notice_id: идентификатор тендера

        Returns:
            True если тендер уже есть в базе
        """
        cursor = self.conn.cursor()
        cursor.execute(
            'SELECT COUNT(*) FROM tenders WHERE notice_id = ?',
            (notice_id,)
        )
        count = cursor.fetchone()[0]
        return count > 0

    def add_tender(self, notice: Dict) -> bool:
        """
        Добавление тендера в базу данных

        Args:
            notice: данные тендера

        Returns:
            True если тендер успешно добавлен
        """
        try:
            # Извлекаем основные поля (адаптировать под реальную структуру API)
            notice_id = notice.get('ND', notice.get('id', str(notice)))
            publication_date = notice.get('PD', '')
            title = notice.get('TI', notice.get('title', ''))
            country = notice.get('CY', '')
            cpv_code = notice.get('PC', '')

            cursor = self.conn.cursor()
            cursor.execute('''
                INSERT INTO tenders (
                    notice_id, publication_date, title,
                    country, cpv_code, data, notified
                )
                VALUES (?, ?, ?, ?, ?, ?, 0)
            ''', (
                str(notice_id),
                str(publication_date),
                str(title)[:500],  # Ограничиваем длину
                str(country),
                str(cpv_code),
                json.dumps(notice, ensure_ascii=False)
            ))

            self.conn.commit()
            logger.info(f"Добавлен новый тендер: {notice_id}")
            return True

        except sqlite3.IntegrityError:
            logger.debug(f"Тендер уже существует: {notice_id}")
            return False
        except Exception as e:
            logger.error(f"Ошибка при добавлении тендера: {e}")
            return False

    def get_new_tenders(self) -> List[Dict]:
        """
        Получение тендеров, о которых еще не было уведомления

        Returns:
            Список новых тендеров
        """
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT data FROM tenders
            WHERE notified = 0
            ORDER BY first_seen DESC
        ''')

        tenders = []
        for row in cursor.fetchall():
            try:
                tender_data = json.loads(row[0])
                tenders.append(tender_data)
            except json.JSONDecodeError as e:
                logger.error(f"Ошибка парсинга JSON из базы: {e}")

        return tenders

    def mark_as_notified(self, notice_id: str):
        """
        Отметить тендер как обработанный

        Args:
            notice_id: идентификатор тендера
        """
        cursor = self.conn.cursor()
        cursor.execute(
            'UPDATE tenders SET notified = 1 WHERE notice_id = ?',
            (str(notice_id),)
        )
        self.conn.commit()
        logger.debug(f"Тендер отмечен как обработанный: {notice_id}")

    def get_statistics(self) -> Dict:
        """
        Получение статистики по базе данных

        Returns:
            Словарь со статистикой
        """
        cursor = self.conn.cursor()

        # Общее количество
        cursor.execute('SELECT COUNT(*) FROM tenders')
        total = cursor.fetchone()[0]

        # Новые (необработанные)
        cursor.execute('SELECT COUNT(*) FROM tenders WHERE notified = 0')
        new = cursor.fetchone()[0]

        # Обработанные
        cursor.execute('SELECT COUNT(*) FROM tenders WHERE notified = 1')
        notified = cursor.fetchone()[0]

        # Последний добавленный
        cursor.execute('''
            SELECT first_seen FROM tenders
            ORDER BY first_seen DESC LIMIT 1
        ''')
        last_row = cursor.fetchone()
        last_added = last_row[0] if last_row else None

        return {
            'total': total,
            'new': new,
            'notified': notified,
            'last_added': last_added
        }

    def cleanup_old_tenders(self, days: int = 90):
        """
        Удаление старых обработанных тендеров

        Args:
            days: количество дней для хранения
        """
        cursor = self.conn.cursor()
        cursor.execute('''
            DELETE FROM tenders
            WHERE notified = 1
            AND first_seen < datetime('now', '-' || ? || ' days')
        ''', (days,))

        deleted = cursor.rowcount
        self.conn.commit()
        logger.info(f"Удалено старых тендеров: {deleted}")

    def close(self):
        """Закрытие соединения с базой данных"""
        if self.conn:
            self.conn.close()
            logger.info("Соединение с базой данных закрыто")

    def __del__(self):
        """Деструктор для гарантированного закрытия соединения"""
        self.close()


if __name__ == "__main__":
    # Пример использования
    db = TenderDatabase()
    stats = db.get_statistics()
    print(f"Статистика базы данных:")
    print(f"  Всего тендеров: {stats['total']}")
    print(f"  Новых: {stats['new']}")
    print(f"  Обработанных: {stats['notified']}")
    print(f"  Последнее добавление: {stats['last_added']}")
