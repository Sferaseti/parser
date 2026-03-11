"""
Real-time tender search API
"""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime
import io

from ..database import get_db
from ..models import User
from ..auth import get_current_active_user
from ted_parser import TEDParser

# Excel generation
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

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
    lang: Optional[str] = "en"
    procurement_level: Optional[str] = None  # national | regional | private
    participation_format: Optional[List[str]] = None  # ['solo','consortium','subcontract']
    doc_languages: Optional[List[str]] = None  # e.g., ['ENG','DEU','RUS']
    nature_of_contract: Optional[List[str]] = None  # ['goods','services','works','rd']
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
        # Sensible default: last 30 days when dates are not provided
        if not search_req.date_from and not search_req.date_to:
            from datetime import date, timedelta
            search_req.date_from = (date.today() - timedelta(days=30)).strftime('%Y-%m-%d')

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
                    "value": "ND,PD,publication-number,notice-title,buyer-name,form-type,organisation-country-buyer,place-of-performance-country-lot,deadline-receipt-tender-date-lot,description-lot,description-proc,BT-27-Lot,BT-27-Lot-Currency,classification-cpv,links"
                },
                "date_from": {"value": search_req.date_from or ""},
                "date_to": {"value": search_req.date_to or ""},
                # Дополнительные фильтры (применяются на клиенте эвристически)
                "procurement_level": {"value": search_req.procurement_level or ""},
                "participation_format": {"value": (search_req.participation_format or [])},
                "doc_languages": {"value": (search_req.doc_languages or [])},
                "nature_of_contract": {"value": (search_req.nature_of_contract or [])}
            },
            "api": {
                "base_url": "https://api.ted.europa.eu/v3",
                "timeout": 30,
                "max_retries": 3
            }
        }

        # Initialize parser with config
        parser = TEDParser(config_dict=config)

        # Fetch multiple pages to ensure we get recent results
        # TED API doesn't support sorting, so we need to fetch multiple pages and sort client-side
        all_results = []
        api_page = 1
        max_api_pages = 10  # Fetch up to 1000 results (10 pages × 100)

        while api_page <= max_api_pages:
            search_response = parser.search_notices(page=api_page, limit=100)

            if not search_response or 'notices' not in search_response:
                break

            notices = search_response['notices']
            if not notices:
                break

            # Apply additional filtering (keywords, min_value, max_value)
            filtered = parser.filter_notices(notices)
            all_results.extend(filtered)

            # If we got less than 100 results, there are no more pages
            if len(notices) < 100:
                break

            api_page += 1

        results = all_results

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

            # Helper: classify procurement level (heuristics on buyer_name)
            def classify_procurement_level(name: Optional[str]) -> str:
                if not name:
                    return 'unknown'
                n = name.lower()
                nat_kw = ['ministry', 'government', 'state', 'federal', 'ministerstvo', 'ministerium', 'ministero']
                reg_kw = ['municipality', 'city', 'council', 'region', 'county', 'comune', 'gmina', 'prefecture']
                priv_kw = ['ltd', 'llc', 'gmbh', 's.p.a', 'sp. z o.o', 'sarl', 'bv', 'oy', 'as', 'ag', 'sa']
                if any(k in n for k in nat_kw):
                    return 'national'
                if any(k in n for k in reg_kw):
                    return 'regional'
                if any(k in n for k in priv_kw):
                    return 'private'
                return 'unknown'

            # Helper: detect participation formats by keywords
            def detect_participation(description_text: Optional[str]) -> List[str]:
                if not description_text:
                    return ['solo']
                d = description_text.lower()
                res = []
                if any(k in d for k in ['consortium', 'joint venture', 'partnership', 'consorcio', 'konsorcjum']):
                    res.append('consortium')
                if any(k in d for k in ['subcontract', 'subcontracting', 'sub-contractor', 'subcontractor']):
                    res.append('subcontract')
                if not res:
                    res.append('solo')
                return res

            # Helper: extract documentation languages from links maps
            def extract_doc_languages(pdf_links: dict, html_links: dict) -> List[str]:
                langs = set()
                for d in (pdf_links or {}), (html_links or {}):
                    if isinstance(d, dict):
                        for k in d.keys():
                            langs.add(str(k).upper())
                return sorted(list(langs))

            # Helper: classify nature by CPV top-level
            def classify_nature_by_cpv(cpv_list: List[str]) -> List[str]:
                res = set()
                for cpv in cpv_list or []:
                    if not cpv or len(cpv) < 2:
                        continue
                    try:
                        prefix = int(str(cpv)[:2])
                    except ValueError:
                        continue
                    if str(cpv).startswith('45'):
                        res.add('works')
                    elif str(cpv).startswith('73'):
                        res.add('rd')
                    elif 30 <= prefix <= 39 or prefix in [3, 9, 22, 24, 48]:
                        res.add('goods')
                    else:
                        res.add('services')
                return sorted(list(res)) if res else ['unknown']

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
                    # Приоритет: Английский -> Немецкий -> Французский -> Испанский -> Итальянский -> Польский -> любой
                    for lang in ['ENG', 'DEU', 'FRA', 'SPA', 'ITA', 'POL']:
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
                    # Приоритет: Английский -> Немецкий -> Французский -> Испанский -> Итальянский -> Польский -> любой
                    for lang in ['ENG', 'DEU', 'FRA', 'SPA', 'ITA', 'POL']:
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

            def _to_float(x):
                try:
                    if x is None:
                        return None
                    if isinstance(x, (int, float)):
                        return float(x)
                    if isinstance(x, str):
                        s = x.replace(' ', '').replace('\u00a0', '')
                        # normalize decimal comma to dot
                        if ',' in s and s.count(',') == 1 and '.' not in s:
                            s = s.replace(',', '.')
                        # keep only digits, dot and minus
                        import re
                        s = re.sub(r'[^0-9\.\-]', '', s)
                        return float(s) if s else None
                    if isinstance(x, dict):
                        # common patterns: {'value': '12345'} or {'amount': '...'}
                        for k in ('value', 'amount', 'val'):
                            if k in x:
                                return _to_float(x[k])
                        # try first dict value
                        for v in x.values():
                            fv = _to_float(v)
                            if fv is not None:
                                return fv
                        return None
                    return None
                except Exception:
                    return None

            estimated_value = None
            if isinstance(value_list, list) and value_list:
                # choose the maximum numeric found in the list
                parsed = [v for v in (_to_float(item) for item in value_list) if v is not None]
                if parsed:
                    estimated_value = max(parsed)

            currency = None
            if isinstance(currency_list, list) and len(currency_list) > 0:
                cur0 = currency_list[0]
                if isinstance(cur0, dict):
                    currency = cur0.get('value') or next(iter(cur0.values()), None)
                else:
                    currency = cur0

            # Extract CPV codes (can be classification-cpv or PC)
            cpv_codes = []
            raw_cpv = tender.get('classification-cpv', []) or tender.get('PC', [])
            if isinstance(raw_cpv, list):
                cpv_codes = [str(x) for x in raw_cpv if isinstance(x, (str, int))]
            elif isinstance(raw_cpv, str):
                cpv_codes = [raw_cpv]

            # Derived attributes
            procurement_level = classify_procurement_level(buyer_name)
            participation = detect_participation(description or '')
            doc_langs = extract_doc_languages(all_pdf_links, all_html_links)
            nature = classify_nature_by_cpv(cpv_codes)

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
                "cpv_codes": cpv_codes,
                "pdf_url": pdf_url,
                "html_url": html_url,
                "all_pdf_links": all_pdf_links,  # Все PDF ссылки на разных языках
                "all_html_links": all_html_links,  # Все HTML ссылки на разных языках
                "url": html_url,  # Основная ссылка для совместимости
                "procurement_level": procurement_level,
                "participation_format": participation,
                "doc_languages": doc_langs,
                "nature_of_contract": nature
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

        # Apply date range filter (server-side safeguard)
        if search_req.date_from or search_req.date_to:
            from datetime import datetime
            df = None
            dt = None
            try:
                if search_req.date_from:
                    df = datetime.strptime(search_req.date_from, '%Y-%m-%d')
                if search_req.date_to:
                    dt = datetime.strptime(search_req.date_to, '%Y-%m-%d')
            except Exception:
                df = dt = None

            def within_range(t):
                pub = t.get('publication_date')
                if not pub or pub == 'N/A':
                    return False
                try:
                    if 'T' in pub:
                        pubd = datetime.strptime(pub.split('T')[0], '%Y-%m-%d')
                    elif '+' in pub:
                        pubd = datetime.strptime(pub.split('+')[0], '%Y-%m-%d')
                    else:
                        pubd = datetime.strptime(pub, '%Y-%m-%d')
                except Exception:
                    return False
                if df and pubd < df:
                    return False
                if dt and pubd > dt:
                    return False
                return True

            tenders = [t for t in tenders if within_range(t)]

        # Сортируем по дате: самые свежие (новые даты) первыми
        tenders.sort(key=get_sort_key, reverse=True)

        # Apply new server-side filters (heuristics)
        def passes_additional_filters(t: dict) -> bool:
            # Budget range filter
            if search_req.min_value is not None:
                ev = t.get('estimated_value')
                if ev is None or ev < (search_req.min_value or 0):
                    return False
            if search_req.max_value is not None and search_req.max_value > 0:
                ev = t.get('estimated_value')
                # если нет значения бюджета, исключаем из результатов при заданном верхнем пороге
                if ev is None or ev > search_req.max_value:
                    return False
            # Procurement level
            if search_req.procurement_level:
                if t.get('procurement_level') != search_req.procurement_level:
                    return False
            # Participation format
            if search_req.participation_format:
                req_set = set(search_req.participation_format)
                if not req_set.intersection(set(t.get('participation_format', []))):
                    return False
            # Documentation languages
            if search_req.doc_languages:
                req_langs = set([s.upper() for s in search_req.doc_languages])
                tender_langs = set([s.upper() for s in t.get('doc_languages', [])])
                if not req_langs.intersection(tender_langs):
                    return False
            # Nature of contract
            if search_req.nature_of_contract:
                req_nature = set(search_req.nature_of_contract)
                if not req_nature.intersection(set(t.get('nature_of_contract', []))):
                    return False
            return True

        tenders = [t for t in tenders if passes_additional_filters(t)]

        # Client-side pagination after sorting
        total_results = len(tenders)
        start_idx = (search_req.page - 1) * search_req.limit
        end_idx = start_idx + search_req.limit
        paginated_tenders = tenders[start_idx:end_idx]

        return {
            "total": total_results,
            "results": paginated_tenders,
            "page": search_req.page,
            "limit": search_req.limit,
            "total_pages": (total_results + search_req.limit - 1) // search_req.limit,
            "message": f"Found {total_results} tenders matching your criteria (showing page {search_req.page})"
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Search failed: {str(e)}"
        )


@router.post("/export-excel")
async def export_to_excel(
    search_req: SearchRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Export all search results to Excel file
    Returns Excel file with all matching tenders (not limited to 100)
    """
    try:
        # Sensible default for export as well (last 30 days)
        if not search_req.date_from and not search_req.date_to:
            from datetime import date, timedelta
            search_req.date_from = (date.today() - timedelta(days=30)).strftime('%Y-%m-%d')
        # Build search configuration (same as regular search)
        config = {
            "filters": {
                "query": {"value": ""},
                "countries": {"value": search_req.countries},
                "cpv_codes": {"value": search_req.cpv_codes},
                "keywords": {"value": search_req.keywords},
                "exclude_keywords": {"value": search_req.exclude_keywords},
                "min_value": {"value": search_req.min_value or 0},
                "max_value": {"value": search_req.max_value or 0},
                "fields": {
                    "value": "ND,PD,publication-number,notice-title,buyer-name,form-type,organisation-country-buyer,place-of-performance-country-lot,deadline-receipt-tender-date-lot,description-lot,description-proc,BT-27-Lot,BT-27-Lot-Currency,classification-cpv,links"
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

        # Initialize parser
        parser = TEDParser(config_dict=config)

        # Get ALL results (paginate through multiple pages)
        all_tenders = []
        page = 1
        max_pages = 10  # Limit to 1000 results (10 pages × 100)

        while page <= max_pages:
            search_response = parser.search_notices(page=page, limit=100)

            if not search_response or 'notices' not in search_response:
                break

            notices = search_response['notices']
            if not notices:
                break

            # Apply additional filtering
            filtered = parser.filter_notices(notices)

            # Process each tender
            for tender in filtered:
                # Extract multilingual fields
                def get_multilingual_value(field_data, priority_langs=['rus', 'eng', 'pol', 'deu']):
                    if not field_data:
                        return None
                    if isinstance(field_data, dict):
                        for lang in priority_langs:
                            if lang in field_data:
                                val = field_data[lang]
                                if isinstance(val, list) and len(val) > 0:
                                    return val[0] if isinstance(val[0], str) else str(val[0])
                                elif isinstance(val, str):
                                    return val
                        for lang_code, val in field_data.items():
                            if isinstance(val, list) and len(val) > 0:
                                return val[0] if isinstance(val[0], str) else str(val[0])
                            elif isinstance(val, str):
                                return val
                    if isinstance(field_data, list) and len(field_data) > 0:
                        return field_data[0].get('value', '') if isinstance(field_data[0], dict) else str(field_data[0])
                    return str(field_data) if field_data else None

                notice_id = tender.get('publication-number', '') or tender.get('ND', 'N/A')
                title = get_multilingual_value(tender.get('notice-title', {})) or 'No title'
                buyer_name = get_multilingual_value(tender.get('buyer-name', {})) or 'N/A'

                publication_date = tender.get('PD', 'N/A')
                if isinstance(publication_date, str) and '+' in publication_date:
                    publication_date = publication_date.split('+')[0]

                form_type = tender.get('form-type', 'N/A')

                buyer_country_list = tender.get('organisation-country-buyer', [])
                buyer_country = buyer_country_list[0] if isinstance(buyer_country_list, list) and len(buyer_country_list) > 0 else 'N/A'

                performance_country_list = tender.get('place-of-performance-country-lot', [])
                performance_country = performance_country_list[0] if isinstance(performance_country_list, list) and len(performance_country_list) > 0 else 'N/A'

                deadline_list = tender.get('deadline-receipt-tender-date-lot', [])
                deadline = None
                if isinstance(deadline_list, list) and len(deadline_list) > 0:
                    deadline = deadline_list[0]
                    if isinstance(deadline, str) and '+' in deadline:
                        deadline = deadline.split('+')[0]

                description_lot = get_multilingual_value(tender.get('description-lot', {}))
                description_proc = get_multilingual_value(tender.get('description-proc', {}))
                description = description_lot or description_proc or ''

                value_list = tender.get('BT-27-Lot', [])
                currency_list = tender.get('BT-27-Lot-Currency', [])

                def _to_float(x):
                    try:
                        if x is None:
                            return None
                        if isinstance(x, (int, float)):
                            return float(x)
                        if isinstance(x, str):
                            s = x.replace(' ', '').replace('\u00a0', '')
                            if ',' in s and s.count(',') == 1 and '.' not in s:
                                s = s.replace(',', '.')
                            import re
                            s = re.sub(r'[^0-9\.\-]', '', s)
                            return float(s) if s else None
                        if isinstance(x, dict):
                            for k in ('value', 'amount', 'val'):
                                if k in x:
                                    return _to_float(x[k])
                            for v in x.values():
                                fv = _to_float(v)
                                if fv is not None:
                                    return fv
                            return None
                        return None
                    except Exception:
                        return None

                estimated_value = None
                if isinstance(value_list, list) and value_list:
                    parsed = [v for v in (_to_float(item) for item in value_list) if v is not None]
                    if parsed:
                        estimated_value = max(parsed)

                currency = None
                if isinstance(currency_list, list) and len(currency_list) > 0:
                    cur0 = currency_list[0]
                    if isinstance(cur0, dict):
                        currency = cur0.get('value') or next(iter(cur0.values()), None)
                    else:
                        currency = cur0

                # Extract URLs from links
                links = tender.get('links', {})
                html_url = ''
                pdf_url = ''

                if isinstance(links, dict):
                    html_links = links.get('html', {})
                    if isinstance(html_links, dict):
                        for lang in ['ENG','DEU','FRA','SPA','ITA','POL']:
                            if lang in html_links:
                                html_url = html_links[lang]
                                break
                        if not html_url and html_links:
                            html_url = list(html_links.values())[0]

                    pdf_links = links.get('pdf', {})
                    if isinstance(pdf_links, dict):
                        for lang in ['ENG','DEU','FRA','SPA','ITA','POL']:
                            if lang in pdf_links:
                                pdf_url = pdf_links[lang]
                                break
                        if not pdf_url and pdf_links:
                            pdf_url = list(pdf_links.values())[0]

                all_tenders.append({
                    'notice_id': notice_id,
                    'title': title,
                    'buyer_name': buyer_name,
                    'buyer_country': buyer_country,
                    'performance_country': performance_country,
                    'publication_date': publication_date,
                    'deadline': deadline or 'N/A',
                    'description': description,
                    'estimated_value': estimated_value,
                    'currency': currency or 'N/A',
                    'form_type': form_type,
                    'html_url': html_url,
                    'pdf_url': pdf_url
                })

            # Check if there are more pages
            if len(notices) < 100:
                break

            page += 1

        # Apply budget filter for export as well
        if search_req.min_value is not None or (search_req.max_value is not None and search_req.max_value > 0):
            def v_ok(v):
                if v is None:
                    return False
                if search_req.min_value is not None and v < (search_req.min_value or 0):
                    return False
                if search_req.max_value is not None and search_req.max_value > 0 and v > search_req.max_value:
                    return False
                return True
            all_tenders = [t for t in all_tenders if v_ok(t.get('estimated_value'))]

        # Apply date range filter for export as well
        if search_req.date_from or search_req.date_to:
            from datetime import datetime
            df = None
            dtl = None
            try:
                if search_req.date_from:
                    df = datetime.strptime(search_req.date_from, '%Y-%m-%d')
                if search_req.date_to:
                    dtl = datetime.strptime(search_req.date_to, '%Y-%m-%d')
            except Exception:
                df = dtl = None

            def in_range(t):
                pub = t.get('publication_date')
                if not pub or pub == 'N/A':
                    return False
                try:
                    if 'T' in pub:
                        pubd = datetime.strptime(pub.split('T')[0], '%Y-%m-%d')
                    elif '+' in pub:
                        pubd = datetime.strptime(pub.split('+')[0], '%Y-%m-%d')
                    else:
                        pubd = datetime.strptime(pub, '%Y-%m-%d')
                except Exception:
                    return False
                if df and pubd < df:
                    return False
                if dtl and pubd > dtl:
                    return False
                return True

            all_tenders = [t for t in all_tenders if in_range(t)]

        # Sort by publication date (newest first)
        def get_sort_key(tender):
            pub_date = tender.get('publication_date', 'N/A')
            if pub_date == 'N/A' or not pub_date or pub_date == '':
                return datetime(1900, 1, 1)
            try:
                if 'T' in pub_date or '+' in pub_date:
                    date_str = pub_date.split('T')[0] if 'T' in pub_date else pub_date.split('+')[0]
                    return datetime.strptime(date_str, '%Y-%m-%d')
                else:
                    return datetime.strptime(pub_date, '%Y-%m-%d')
            except:
                return datetime(1900, 1, 1)

        all_tenders.sort(key=get_sort_key, reverse=True)

        # Create Excel file
        wb = Workbook()
        ws = wb.active
        ws.title = "TED Tenders"

        # Define header style
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF", size=11)
        header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

        border_side = Side(style='thin', color="000000")
        border = Border(left=border_side, right=border_side, top=border_side, bottom=border_side)

        # Headers (always English as requested)
        headers = [
            "Notice ID",
            "Tender Title",
            "Buyer",
            "Buyer Country",
            "Performance Country",
            "Publication Date",
            "Submission Deadline",
            "Description",
            "Budget",
            "Currency",
            "Form Type",
            "HTML Link",
            "PDF Link",
        ]

        # Write headers
        for col_num, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_num)
            cell.value = header
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = header_alignment
            cell.border = border

        # Set column widths
        column_widths = [20, 50, 30, 15, 15, 15, 15, 60, 15, 10, 15, 50, 50]
        for col_num, width in enumerate(column_widths, 1):
            ws.column_dimensions[get_column_letter(col_num)].width = width

        # Write data
        for row_num, tender in enumerate(all_tenders, 2):
            data = [
                tender['notice_id'],
                tender['title'],
                tender['buyer_name'],
                tender['buyer_country'],
                tender['performance_country'],
                tender['publication_date'],
                tender['deadline'],
                tender['description'][:500] if tender['description'] else '',  # Limit description
                tender['estimated_value'] if tender['estimated_value'] else '',
                tender['currency'],
                tender['form_type'],
                tender['html_url'],
                tender['pdf_url']
            ]

            for col_num, value in enumerate(data, 1):
                cell = ws.cell(row=row_num, column=col_num)
                cell.value = value
                cell.border = border
                cell.alignment = Alignment(vertical="top", wrap_text=True)
                if col_num == 9 and isinstance(value, (int, float)):
                    cell.number_format = '#,##0.00'

        # Freeze header row
        ws.freeze_panes = "A2"

        # Save to bytes
        excel_file = io.BytesIO()
        wb.save(excel_file)
        excel_file.seek(0)

        # Generate filename with timestamp
        filename = f"TED_Tenders_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"

        # Return as downloadable file
        return StreamingResponse(
            excel_file,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f"attachment; filename={filename}"
            }
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Excel export failed: {str(e)}"
        )
