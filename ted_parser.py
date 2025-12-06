"""
TED (Tenders Electronic Daily) Parser
Парсер для получения тендеров с европейской платформы TED
"""

import json
import time
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
import requests


# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('ted_parser.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


class TEDParser:
    """Класс для работы с TED API"""

    def __init__(self, config_path: str = 'config.json', config_dict: Dict = None):
        """
        Инициализация парсера

        Args:
            config_path: путь к файлу конфигурации
            config_dict: конфигурация как словарь (если указан, config_path игнорируется)
        """
        if config_dict:
            self.config = config_dict
        else:
            self.config = self._load_config(config_path)

        self.base_url = self.config['api']['base_url']
        self.timeout = self.config['api']['timeout']
        self.max_retries = self.config['api']['max_retries']
        self.session = requests.Session()

    def _load_config(self, config_path: str) -> Dict:
        """Загрузка конфигурации из файла"""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            logger.error(f"Файл конфигурации {config_path} не найден")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"Ошибка парсинга JSON в {config_path}: {e}")
            raise

    def build_query(self) -> str:
        """
        Построение query строки на основе фильтров

        Returns:
            Строка запроса в формате TED API Expert Query
        """
        filters = self.config['filters']
        query_parts = []

        # Основной query из конфига
        if filters['query']['value']:
            query_parts.append(filters['query']['value'])

        # Страны (используем правильный синтаксис: buyer-country=DEU)
        if filters['countries']['value']:
            country_queries = [f"buyer-country={c}" for c in filters['countries']['value']]
            if len(country_queries) > 1:
                query_parts.append(f"({' OR '.join(country_queries)})")
            else:
                query_parts.append(country_queries[0])

        # CPV коды (используем classification-cpv согласно TED API документации)
        if filters['cpv_codes']['value']:
            # Используем IN оператор для множественных CPV кодов (рекомендовано TED API)
            if len(filters['cpv_codes']['value']) > 1:
                cpv_list = ' '.join(filters['cpv_codes']['value'])
                query_parts.append(f"classification-cpv IN ({cpv_list})")
            else:
                query_parts.append(f"classification-cpv={filters['cpv_codes']['value'][0]}")

        # Даты публикации (используем PD - publication date)
        date_from = filters.get('date_from', {}).get('value', '')
        date_to = filters.get('date_to', {}).get('value', '')

        # Логика фильтра по датам
        # Применяем фильтр ТОЛЬКО если пользователь явно указал даты
        if date_from:
            # Если пользователь указал дату "от" - используем её
            date_from_formatted = date_from.replace('-', '')
            query_parts.append(f"PD>={date_from_formatted}")

        if date_to:
            # Преобразуем YYYY-MM-DD в YYYYMMDD
            date_to_formatted = date_to.replace('-', '')
            query_parts.append(f"PD<={date_to_formatted}")

        # Объединяем все части через AND
        query = ' AND '.join(query_parts) if query_parts else ""

        logger.info(f"Построен query: {query}")
        return query

    def search_notices(self, page: int = 1, limit: int = 100) -> Optional[Dict[str, Any]]:
        """
        Поиск тендеров через API

        Args:
            page: номер страницы
            limit: количество результатов на странице (макс 100)

        Returns:
            Словарь с результатами или None при ошибке
        """
        url = f"{self.base_url}/notices/search"

        # Построить query с фильтрами (включая автоматический фильтр за 6 месяцев)
        query = self.build_query()

        # API v3 использует POST запросы с JSON телом
        payload = {
            'query': query,
            'fields': [f.strip() for f in self.config['filters']['fields']['value'].split(',')],
            'page': page,
            'limit': min(limit, 100)  # API ограничение
            # Примечание: 'sort' не поддерживается TED API v3, сортировка на клиенте
        }

        headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }

        for attempt in range(self.max_retries):
            try:
                logger.info(f"Запрос к TED API (страница {page}, попытка {attempt + 1})")
                logger.debug(f"Query: {query}")

                response = self.session.post(
                    url,
                    json=payload,
                    headers=headers,
                    timeout=self.timeout
                )
                response.raise_for_status()

                data = response.json()
                logger.info(f"Получено {len(data.get('notices', []))} тендеров")
                return data

            except requests.exceptions.RequestException as e:
                logger.error(f"Ошибка при запросе к API (попытка {attempt + 1}): {e}")
                if hasattr(e, 'response') and e.response is not None:
                    try:
                        error_data = e.response.json()
                        logger.error(f"Детали ошибки: {error_data}")
                    except:
                        pass
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                else:
                    logger.error("Превышено максимальное количество попыток")
                    return None
            except json.JSONDecodeError as e:
                logger.error(f"Ошибка парсинга JSON ответа: {e}")
                return None

        return None

    def filter_notices(self, notices: List[Dict]) -> List[Dict]:
        """
        Дополнительная фильтрация тендеров по ключевым словам и стоимости

        Args:
            notices: список тендеров

        Returns:
            Отфильтрованный список тендеров
        """
        filters = self.config['filters']
        filtered = []

        for notice in notices:
            # Получаем текстовый контент для поиска
            content = json.dumps(notice).lower()

            # Проверка на включающие ключевые слова
            if filters['keywords']['value']:
                if not all(kw.lower() in content for kw in filters['keywords']['value']):
                    continue

            # Проверка на исключающие ключевые слова
            if filters['exclude_keywords']['value']:
                if any(kw.lower() in content for kw in filters['exclude_keywords']['value']):
                    continue

            # Проверка на стоимость (BT-27-Lot поле)
            # Поддерживаем как старое поле 'value', так и новое 'BT-27-Lot'
            value = None

            # Попробуем получить значение из BT-27-Lot (новый формат)
            if 'BT-27-Lot' in notice:
                value_list = notice['BT-27-Lot']
                if isinstance(value_list, list) and len(value_list) > 0:
                    try:
                        value = float(value_list[0])
                    except (ValueError, TypeError):
                        pass
            # Fallback на старое поле 'value'
            elif 'value' in notice:
                try:
                    value = float(notice['value'])
                except (ValueError, TypeError):
                    pass

            # Применяем фильтр по стоимости
            if value is not None:
                min_val = filters.get('min_value', {}).get('value')
                max_val = filters.get('max_value', {}).get('value')

                if min_val is not None and min_val > 0:
                    if value < min_val:
                        continue

                if max_val is not None and max_val > 0:
                    if value > max_val:
                        continue

            filtered.append(notice)

        logger.info(f"После фильтрации осталось {len(filtered)} из {len(notices)} тендеров")
        return filtered

    def get_all_notices(self, max_pages: int = 10) -> List[Dict]:
        """
        Получение всех тендеров с учетом пагинации

        Args:
            max_pages: максимальное количество страниц для загрузки

        Returns:
            Список всех тендеров
        """
        all_notices = []
        page = 1

        while page <= max_pages:
            result = self.search_notices(page=page)

            if not result:
                break

            # API v3 возвращает notices в поле 'notices'
            notices = result.get('notices', [])
            if not notices:
                logger.info("Больше нет результатов")
                break

            # Применяем дополнительную фильтрацию
            filtered_notices = self.filter_notices(notices)
            all_notices.extend(filtered_notices)

            # Проверяем, есть ли еще страницы
            total = result.get('total', 0)
            current_count = page * 100

            if current_count >= total:
                logger.info(f"Получены все результаты (всего {total})")
                break

            page += 1
            time.sleep(1)  # Небольшая задержка между запросами

        logger.info(f"Всего получено {len(all_notices)} отфильтрованных тендеров")
        return all_notices


if __name__ == "__main__":
    # Пример использования
    parser = TEDParser('config.json')
    notices = parser.get_all_notices(max_pages=5)

    print(f"\nНайдено тендеров: {len(notices)}")

    if notices:
        print("\nПервый тендер:")
        print(json.dumps(notices[0], indent=2, ensure_ascii=False))
