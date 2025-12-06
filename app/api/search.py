"""
Real-time tender search API
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel

from ..database import get_db
from ..models import User
from ..auth import get_current_active_user
from ted_parser import TEDParser

router = APIRouter(prefix="/api/search", tags=["search"])


class SearchRequest(BaseModel):
    """Search request model"""
    countries: List[str] = []
    cpv_codes: List[str] = []
    keywords: List[str] = []
    exclude_keywords: List[str] = []
    min_value: Optional[int] = None
    max_value: Optional[int] = None
    date_from: Optional[str] = None  # Format: YYYY-MM-DD
    date_to: Optional[str] = None    # Format: YYYY-MM-DD
    deadline_from: Optional[str] = None  # Format: YYYY-MM-DD
    deadline_to: Optional[str] = None    # Format: YYYY-MM-DD
    page: int = 1
    limit: int = 100


class TenderResult(BaseModel):
    """Tender search result"""
    notice_id: str
    title: str
    buyer_name: Optional[str] = None
    country: Optional[str] = None
    publication_date: Optional[str] = None
    deadline: Optional[str] = None
    value: Optional[float] = None
    currency: Optional[str] = None
    cpv_codes: List[str] = []
    description: Optional[str] = None
    url: Optional[str] = None


@router.post("/tenders", response_model=dict)
def search_tenders(
    search_req: SearchRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Perform real-time tender search
    Returns list of matching tenders from TED API
    """

    try:
        # Build search configuration
        config = {
            "filters": {
                "query": {"value": ""},  # Base query (will be built from other filters)
                "countries": {"value": search_req.countries},  # Pass as list, not comma-separated string
                "cpv_codes": {"value": search_req.cpv_codes},  # Pass as list, not comma-separated string
                "keywords": {"value": search_req.keywords},  # Pass as list
                "exclude_keywords": {"value": search_req.exclude_keywords},  # Pass as list
                "min_value": {"value": search_req.min_value or 0},
                "max_value": {"value": search_req.max_value or 0},
                "fields": {
                    # Используем только проверенные поля, которые точно возвращает TED API
                    # links объект приходит автоматически и содержит PDF/HTML ссылки
                    "value": "ND,PD,publication-number,notice-title,buyer-name,form-type,organisation-country-buyer,place-of-performance-country-lot,deadline-receipt-tender-date-lot,description-lot,description-proc,BT-27-Lot,BT-27-Lot-Currency"
                },
                "date_from": {"value": search_req.date_from or ""},
                "date_to": {"value": search_req.date_to or ""}
            },
            "api": {
                "base_url": "https://api.ted.europa.eu/v3",
                "timeout": 30,
                "max_retries": 3
            }
        }

        # Initialize parser with config
        parser = TEDParser(config_dict=config)

        # Perform search with pagination
        search_response = parser.search_notices(page=search_req.page, limit=search_req.limit)

        # Extract results from response
        if not search_response or 'notices' not in search_response:
            results = []
        else:
            notices = search_response['notices']
            # Apply additional filtering (keywords, min_value, max_value)
            results = parser.filter_notices(notices)

        # Format results
        tenders = []
        for tender in results:
            # Extract data from multilingual fields
            def get_multilingual_value(field_data, priority_langs=['rus', 'eng', 'pol', 'deu']):
                """Extract value from multilingual field - prioritize Russian, then English, etc."""
                if not field_data:
                    return None

                # If it's a dict with language codes
                if isinstance(field_data, dict):
                    # Try priority languages first
                    for lang in priority_langs:
                        if lang in field_data:
                            val = field_data[lang]
                            if isinstance(val, list) and len(val) > 0:
                                return val[0] if isinstance(val[0], str) else str(val[0])
                            elif isinstance(val, str):
                                return val

                    # Use first available language
                    for lang_code, val in field_data.items():
                        if isinstance(val, list) and len(val) > 0:
                            return val[0] if isinstance(val[0], str) else str(val[0])
                        elif isinstance(val, str):
                            return val

                # If it's a list
                if isinstance(field_data, list) and len(field_data) > 0:
                    return field_data[0].get('value', '') if isinstance(field_data[0], dict) else str(field_data[0])

                return str(field_data) if field_data else None

            pub_number = tender.get('publication-number', '')
            notice_id = pub_number or tender.get('ND', 'N/A')

            # Extract multilingual title (приоритет: русский -> английский -> польский -> немецкий -> любой)
            title = get_multilingual_value(tender.get('notice-title', {})) or 'No title'

            # Extract buyer name (multilingual)
            buyer_name = get_multilingual_value(tender.get('buyer-name', {})) or 'N/A'

            # Extract publication date (PD field)
            publication_date = tender.get('PD', 'N/A')
            # Clean up date format (remove timezone if present)
            if isinstance(publication_date, str) and '+' in publication_date:
                publication_date = publication_date.split('+')[0]

            # Extract form type
            form_type = tender.get('form-type', 'N/A')

            # Extract links object (contains PDF, HTML, XML URLs in all languages)
            links = tender.get('links', {})
            pdf_url = None
            html_url = None
            all_pdf_links = {}
            all_html_links = {}

            if isinstance(links, dict):
                # Extract PDF links for all languages
                pdf_links = links.get('pdf', {})
                if isinstance(pdf_links, dict):
                    all_pdf_links = pdf_links
                    # Приоритет: Русский -> Английский -> Польский -> любой
                    for lang in ['RUS', 'ENG', 'POL', 'DEU']:
                        if lang in pdf_links:
                            pdf_url = pdf_links[lang]
                            break
                    # If no priority language found, use first available
                    if not pdf_url and pdf_links:
                        pdf_url = list(pdf_links.values())[0]

                # Extract HTML links
                html_links = links.get('html', {})
                if isinstance(html_links, dict):
                    all_html_links = html_links
                    # Приоритет: Русский -> Английский -> Польский -> любой
                    for lang in ['RUS', 'ENG', 'POL', 'DEU']:
                        if lang in html_links:
                            html_url = html_links[lang]
                            break
                    # If no priority language found, use first available
                    if not html_url and html_links:
                        html_url = list(html_links.values())[0]

            # Extract country (buyer country)
            buyer_country_list = tender.get('organisation-country-buyer', [])
            buyer_country = buyer_country_list[0] if isinstance(buyer_country_list, list) and len(buyer_country_list) > 0 else None

            # Extract place of performance country
            performance_country_list = tender.get('place-of-performance-country-lot', [])
            performance_country = performance_country_list[0] if isinstance(performance_country_list, list) and len(performance_country_list) > 0 else None

            # Extract deadline
            deadline_list = tender.get('deadline-receipt-tender-date-lot', [])
            deadline = None
            if isinstance(deadline_list, list) and len(deadline_list) > 0:
                deadline = deadline_list[0]
                # Clean up deadline format (remove timezone if present)
                if isinstance(deadline, str) and '+' in deadline:
                    deadline = deadline.split('+')[0]

            # Extract description (prioritize lot description, fallback to proc description)
            description_lot = get_multilingual_value(tender.get('description-lot', {}))
            description_proc = get_multilingual_value(tender.get('description-proc', {}))
            description = description_lot or description_proc

            # Truncate description to 300 characters for preview
            description_preview = None
            if description:
                description_preview = description[:300] + '...' if len(description) > 300 else description

            # Extract budget/value (BT-27-Lot - estimated value)
            value_list = tender.get('BT-27-Lot', [])
            currency_list = tender.get('BT-27-Lot-Currency', [])

            estimated_value = None
            currency = None

            if isinstance(value_list, list) and len(value_list) > 0:
                # Берем первое (максимальное) значение
                try:
                    estimated_value = float(value_list[0])
                except (ValueError, TypeError):
                    estimated_value = None

            if isinstance(currency_list, list) and len(currency_list) > 0:
                currency = currency_list[0]

            tenders.append({
                "notice_id": notice_id,
                "title": title,
                "buyer_name": buyer_name,
                "buyer_country": buyer_country,  # Страна заказчика
                "performance_country": performance_country,  # Страна выполнения
                "publication_date": publication_date,
                "deadline": deadline,  # Дедлайн подачи заявок
                "description": description_preview,  # Краткое описание
                "estimated_value": estimated_value,  # Оценочная стоимость
                "currency": currency,  # Валюта
                "form_type": form_type,
                "pdf_url": pdf_url,
                "html_url": html_url,
                "all_pdf_links": all_pdf_links,  # Все PDF ссылки на разных языках
                "all_html_links": all_html_links,  # Все HTML ссылки на разных языках
                "url": html_url  # Основная ссылка для совместимости
            })

        # Sort by publication date (newest first) - показываем самые свежие тендеры первыми
        from datetime import datetime

        def get_sort_key(tender):
            pub_date = tender.get('publication_date', 'N/A')
            # Если даты нет, возвращаем очень старую дату
            if pub_date == 'N/A' or not pub_date or pub_date == '':
                return datetime(1900, 1, 1)

            try:
                # Парсим дату в формате YYYY-MM-DD или ISO формате
                if 'T' in pub_date or '+' in pub_date:
                    # ISO формат с временем
                    date_str = pub_date.split('T')[0] if 'T' in pub_date else pub_date.split('+')[0]
                    return datetime.strptime(date_str, '%Y-%m-%d')
                else:
                    # Простой формат YYYY-MM-DD
                    return datetime.strptime(pub_date, '%Y-%m-%d')
            except:
                return datetime(1900, 1, 1)

        # Сортируем по дате: самые свежие (новые даты) первыми
        tenders.sort(key=get_sort_key, reverse=True)

        return {
            "total": len(tenders),
            "results": tenders,
            "message": f"Found {len(tenders)} tenders matching your criteria"
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Search failed: {str(e)}"
        )
