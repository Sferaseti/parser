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
    limit: int = 20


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
                "keywords": {"value": ",".join(search_req.keywords) if search_req.keywords else ""},
                "exclude_keywords": {"value": ",".join(search_req.exclude_keywords) if search_req.exclude_keywords else ""},
                "min_value": {"value": search_req.min_value or 0},
                "max_value": {"value": search_req.max_value or 0},
                "fields": {
                    "value": "publication-number,notice-title,buyer-name,buyer-city,buyer-email,buyer-internet-address,publication-date,description-lot,description-proc,estimated-value-lot,additional-classification-lot,document-url-lot,deadline-date-lot,place-of-performance-city-lot,contract-nature,touchpoint-contact-point-buyer,touchpoint-tel-buyer,touchpoint-email-buyer"
                },
                "date_from": {"value": ""},  # Will use default (last 30 days)
                "date_to": {"value": ""}
            },
            "api": {
                "base_url": "https://api.ted.europa.eu/v3",
                "timeout": 30,
                "max_retries": 3
            }
        }

        # Initialize parser with config
        parser = TEDParser(config_dict=config)

        # Perform search
        search_response = parser.search_notices(limit=search_req.limit)

        # Extract results from response
        if not search_response or 'notices' not in search_response:
            results = []
        else:
            results = search_response['notices']

        # Format results
        tenders = []
        for tender in results:
            # Extract data from multilingual fields
            def get_multilingual_value(field_data):
                """Extract value from multilingual field - prioritize Russian, then English"""
                if not field_data:
                    return None

                # If it's a dict with language codes
                if isinstance(field_data, dict):
                    # Try Russian first, then English, then any language
                    for lang in ['rus', 'eng', 'deu']:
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
            notice_id = pub_number or 'N/A'
            title = get_multilingual_value(tender.get('notice-title', [])) or 'No title'
            buyer_name = get_multilingual_value(tender.get('buyer-name', [])) or 'N/A'

            # Build TED URL
            ted_url = f"https://ted.europa.eu/en/notice/-/detail/{pub_number}" if pub_number else None

            # Extract publication date
            publication_date = tender.get('publication-date', 'N/A')

            # Extract deadline
            deadline = get_multilingual_value(tender.get('deadline-date-lot', {}))

            # Extract description - try both lot and procedure level
            description_lot = get_multilingual_value(tender.get('description-lot', {}))
            description_proc = get_multilingual_value(tender.get('description-proc', {}))
            description = description_lot or description_proc or title

            # Extract place of performance city
            country = get_multilingual_value(tender.get('place-of-performance-city-lot', {}))

            # Extract buyer city
            buyer_city = get_multilingual_value(tender.get('buyer-city', {})) or 'N/A'

            # Extract buyer contact information
            buyer_email = get_multilingual_value(tender.get('buyer-email', {})) or get_multilingual_value(tender.get('touchpoint-email-buyer', {}))
            buyer_website = get_multilingual_value(tender.get('buyer-internet-address', {}))
            buyer_contact_person = get_multilingual_value(tender.get('touchpoint-contact-point-buyer', {}))
            buyer_phone = get_multilingual_value(tender.get('touchpoint-tel-buyer', {}))

            # Extract contract nature/type
            contract_nature = get_multilingual_value(tender.get('contract-nature', {}))

            # Extract estimated value
            value = None
            currency = 'EUR'
            estimated_value_data = tender.get('estimated-value-lot', {})
            # estimated-value-lot might be multilingual or have direct value
            if isinstance(estimated_value_data, dict):
                # Try to get first language value if multilingual
                for lang_code, values in estimated_value_data.items():
                    if isinstance(values, list) and len(values) > 0:
                        val_dict = values[0] if isinstance(values[0], dict) else {}
                        value = val_dict.get('amount') or val_dict.get('value')
                        currency = val_dict.get('currency', 'EUR')
                        break

            # Extract CPV codes from additional-classification-lot
            cpv_codes = []
            classifications = tender.get('additional-classification-lot', {})
            if isinstance(classifications, dict):
                # Multilingual format
                for lang_code, cls_list in classifications.items():
                    if isinstance(cls_list, list):
                        for cls in cls_list:
                            if isinstance(cls, (str, int)):
                                cpv_codes.append(str(cls))
                            elif isinstance(cls, dict):
                                code = cls.get('code') or cls.get('value')
                                if code:
                                    cpv_codes.append(str(code))
                    break  # Just use first language

            # Extract document URLs from document-url-lot
            documents = []
            doc_urls = tender.get('document-url-lot', {})
            if isinstance(doc_urls, dict):
                # Multilingual format
                for lang_code, url_list in doc_urls.items():
                    if isinstance(url_list, list):
                        for url_item in url_list:
                            if isinstance(url_item, str):
                                documents.append(url_item)
                            elif isinstance(url_item, dict):
                                url = url_item.get('url') or url_item.get('value')
                                if url:
                                    documents.append(url)
                    break  # Just use first language

            # Links contain PDF and HTML URLs
            links = tender.get('links', {})
            if isinstance(links, dict):
                # Add PDF link (English version)
                pdf_links = links.get('pdf', {})
                if isinstance(pdf_links, dict):
                    eng_pdf = pdf_links.get('ENG')
                    if eng_pdf:
                        documents.append(eng_pdf)

            tenders.append({
                "notice_id": notice_id,
                "title": title,
                "buyer_name": buyer_name,
                "buyer_city": buyer_city,
                "buyer_email": buyer_email,
                "buyer_website": buyer_website,
                "buyer_contact_person": buyer_contact_person,
                "buyer_phone": buyer_phone,
                "country": country,
                "publication_date": publication_date,
                "deadline": deadline,
                "value": value,
                "currency": currency,
                "cpv_codes": cpv_codes,
                "description": description,
                "contract_nature": contract_nature,
                "url": ted_url,
                "documents": documents
            })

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
