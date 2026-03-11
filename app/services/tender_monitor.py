"""
Tender monitoring service
Integrates with existing TED parser
"""

import sys
import os
from pathlib import Path
from typing import List, Dict
from sqlalchemy.orm import Session
import logging

# Add parent directory to path to import existing parser
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from ted_parser import TEDParser
from database import TenderDatabase
from notifications import NotificationService
from app.models import Subscription, NotificationLog, User

logger = logging.getLogger(__name__)


def search_tenders(
    countries: List[str] = None,
    cpv_codes: List[str] = None,
    keywords: List[str] = None,
    exclude_keywords: List[str] = None,
    min_value: float = None,
    max_value: float = None,
    date_from: str = None,
    date_to: str = None,
    page_num: int = 1,
    page_size: int = 100
) -> List[Dict]:
    """
    Search for tenders using TEDParser

    Args:
        countries: List of country codes (e.g., ['PL', 'DE'])
        cpv_codes: List of CPV codes
        keywords: List of keywords to search for
        exclude_keywords: List of keywords to exclude
        min_value: Minimum tender value
        max_value: Maximum tender value
        date_from: Start date (YYYY-MM-DD)
        date_to: End date (YYYY-MM-DD)
        page_num: Page number
        page_size: Number of results per page

    Returns:
        List of tender dictionaries
    """
    try:
        # Build parser configuration
        config = {
            "filters": {
                "query": {"value": ""},
                "fields": {
                    "value": "ND,PD,publication-number,notice-title,buyer-name,form-type,organisation-country-buyer,place-of-performance-country-lot,deadline-receipt-tender-date-lot,description-lot,description-proc,BT-27-Lot,BT-27-Lot-Currency,classification-cpv,links"
                },
                "keywords": {"value": keywords or []},
                "exclude_keywords": {"value": exclude_keywords or []},
                "countries": {"value": countries or []},
                "cpv_codes": {"value": cpv_codes or []},
                "min_value": {"value": min_value},
                "max_value": {"value": max_value},
                "date_from": {"value": date_from or ""},
                "date_to": {"value": date_to or ""}
            },
            "notifications": {"enabled": False},
            "api": {
                "base_url": "https://api.ted.europa.eu/v3",
                "timeout": 30,
                "max_retries": 3
            }
        }

        parser = TEDParser(config_dict=config)
        search_response = parser.search_notices(page=page_num, limit=page_size)
        if not search_response or 'notices' not in search_response:
            return []
        notices = search_response.get('notices', [])
        filtered = parser.filter_notices(notices)

        def get_multilingual_value(field_data, priority_langs=('eng', 'deu', 'fra', 'spa', 'ita', 'pol', 'rus')):
            if not field_data:
                return None
            if isinstance(field_data, dict):
                lowered = {str(k).lower(): v for k, v in field_data.items()}
                for lang in priority_langs:
                    if lang in lowered:
                        val = lowered[lang]
                        if isinstance(val, list) and len(val) > 0:
                            return val[0] if isinstance(val[0], str) else str(val[0])
                        if isinstance(val, str):
                            return val
                for val in field_data.values():
                    if isinstance(val, list) and len(val) > 0:
                        return val[0] if isinstance(val[0], str) else str(val[0])
                    if isinstance(val, str):
                        return val
                return None
            if isinstance(field_data, list) and len(field_data) > 0:
                first = field_data[0]
                if isinstance(first, dict):
                    return first.get('value', '')
                return str(first)
            return str(field_data)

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
                    import re as _re
                    s = _re.sub(r'[^0-9\.\-]', '', s)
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

        tenders: List[Dict] = []
        for tender in filtered:
            notice_id = tender.get('publication-number', '') or tender.get('ND', 'N/A')
            title = get_multilingual_value(tender.get('notice-title', {})) or 'No title'
            buyer_name = get_multilingual_value(tender.get('buyer-name', {})) or ''
            publication_date = tender.get('PD', '')
            if isinstance(publication_date, str) and '+' in publication_date:
                publication_date = publication_date.split('+')[0]
            if isinstance(publication_date, str) and 'T' in publication_date:
                publication_date = publication_date.split('T')[0]
            form_type = tender.get('form-type', '')

            buyer_country_list = tender.get('organisation-country-buyer', [])
            buyer_country = buyer_country_list[0] if isinstance(buyer_country_list, list) and buyer_country_list else ''
            performance_country_list = tender.get('place-of-performance-country-lot', [])
            performance_country = performance_country_list[0] if isinstance(performance_country_list, list) and performance_country_list else ''

            deadline_list = tender.get('deadline-receipt-tender-date-lot', [])
            deadline = ''
            if isinstance(deadline_list, list) and deadline_list:
                deadline = deadline_list[0]
            if isinstance(deadline, str) and '+' in deadline:
                deadline = deadline.split('+')[0]
            if isinstance(deadline, str) and 'T' in deadline:
                deadline = deadline.split('T')[0]

            description_lot = get_multilingual_value(tender.get('description-lot', {}))
            description_proc = get_multilingual_value(tender.get('description-proc', {}))
            description = description_lot or description_proc or ''

            value_list = tender.get('BT-27-Lot', [])
            estimated_value = None
            if isinstance(value_list, list) and value_list:
                parsed = [v for v in (_to_float(item) for item in value_list) if v is not None]
                if parsed:
                    estimated_value = max(parsed)

            currency_list = tender.get('BT-27-Lot-Currency', [])
            currency = ''
            if isinstance(currency_list, list) and currency_list:
                cur0 = currency_list[0]
                if isinstance(cur0, dict):
                    currency = cur0.get('value') or next(iter(cur0.values()), '')
                else:
                    currency = cur0

            links = tender.get('links', {})
            html_url = ''
            pdf_url = ''
            if isinstance(links, dict):
                html_links = links.get('html', {})
                if isinstance(html_links, dict):
                    for lang in ['ENG', 'DEU', 'FRA', 'SPA', 'ITA', 'POL', 'RUS']:
                        if lang in html_links:
                            html_url = html_links[lang]
                            break
                    if not html_url and html_links:
                        html_url = list(html_links.values())[0]
                pdf_links = links.get('pdf', {})
                if isinstance(pdf_links, dict):
                    for lang in ['ENG', 'DEU', 'FRA', 'SPA', 'ITA', 'POL', 'RUS']:
                        if lang in pdf_links:
                            pdf_url = pdf_links[lang]
                            break
                    if not pdf_url and pdf_links:
                        pdf_url = list(pdf_links.values())[0]

            tenders.append({
                'notice_id': notice_id,
                'title': title,
                'buyer_name': buyer_name,
                'buyer_country': buyer_country,
                'performance_country': performance_country,
                'publication_date': publication_date,
                'deadline': deadline,
                'description': description,
                'estimated_value': estimated_value,
                'currency': currency,
                'form_type': form_type,
                'html_url': html_url,
                'pdf_url': pdf_url,
                'url': html_url
            })

        return tenders

    except Exception as e:
        logger.error(f"Error searching tenders: {e}")
        return []


class TenderMonitorService:
    """Service for monitoring tenders for all subscriptions"""

    def __init__(self, db_session: Session):
        self.db_session = db_session
        self.tender_db = TenderDatabase()

    def check_all_subscriptions(self):
        """Check all active subscriptions for new tenders"""
        logger.info("Starting tender monitoring for all subscriptions...")

        # Get all active subscriptions
        subscriptions = self.db_session.query(Subscription).filter(
            Subscription.is_active == True
        ).all()

        logger.info(f"Found {len(subscriptions)} active subscriptions")

        for subscription in subscriptions:
            try:
                self._check_subscription(subscription)
            except Exception as e:
                logger.error(f"Error checking subscription {subscription.id}: {e}")

    def _check_subscription(self, subscription: Subscription):
        """Check single subscription for new tenders"""
        logger.info(f"Checking subscription: {subscription.name} (ID: {subscription.id})")

        # Build configuration for parser
        config = self._build_parser_config(subscription)

        # Initialize parser with custom config
        parser = TEDParser(config_dict=config)

        # Get tenders
        tenders = parser.get_all_notices(max_pages=2)

        if not tenders:
            logger.info(f"No tenders found for subscription {subscription.id}")
            return

        logger.info(f"Found {len(tenders)} tenders for subscription {subscription.id}")

        # Check which tenders are new
        new_tenders = []
        for tender in tenders:
            notice_id = tender.get('ND', tender.get('publication-number', str(tender)))

            # Check if we already notified about this tender for this subscription
            already_notified = self.db_session.query(NotificationLog).filter(
                NotificationLog.subscription_id == subscription.id,
                NotificationLog.tender_id == notice_id
            ).first()

            if not already_notified:
                new_tenders.append(tender)

                # Save to global tender database
                self.tender_db.add_tender(tender)

        if new_tenders:
            logger.info(f"Found {len(new_tenders)} NEW tenders for subscription {subscription.id}")
            self._send_notifications(subscription, new_tenders)

    def _build_parser_config(self, subscription: Subscription) -> dict:
        """Build parser configuration from subscription"""
        return {
            "filters": {
                "query": {"value": ""},
                "fields": {
                    "value": "ND,PD,publication-number,notice-title,buyer-name,form-type"
                },
                "keywords": {"value": subscription.keywords or []},
                "exclude_keywords": {"value": subscription.exclude_keywords or []},
                "countries": {"value": subscription.countries or []},
                "cpv_codes": {"value": subscription.cpv_codes or []},
                "min_value": {"value": subscription.min_value},
                "max_value": {"value": subscription.max_value}
            },
            "notifications": {"enabled": False},  # We handle notifications ourselves
            "api": {
                "base_url": "https://api.ted.europa.eu/v3",
                "timeout": 30,
                "max_retries": 3
            }
        }

    def _send_notifications(self, subscription: Subscription, tenders: List[Dict]):
        """Send notifications for new tenders"""
        # Get user
        user = self.db_session.query(User).filter(User.id == subscription.user_id).first()

        if not user:
            logger.error(f"User not found for subscription {subscription.id}")
            return

        # Build notification config
        notification_config = {
            "notifications": {
                "enabled": True,
                "type": self._get_notification_type(subscription),
                "email": {
                    "enabled": subscription.notify_email,
                    "to_email": user.email
                },
                "telegram": {
                    "enabled": subscription.notify_telegram,
                    "chat_id": subscription.telegram_chat_id
                }
            }
        }

        # Send notifications
        notifier = NotificationService(notification_config)

        for tender in tenders:
            notice_id = tender.get('ND', tender.get('publication-number', str(tender)))

            try:
                # Send notification
                notifier.send_notifications([tender])

                # Log successful notification
                self._log_notification(
                    subscription.id,
                    notice_id,
                    self._get_notification_type(subscription),
                    "sent"
                )

            except Exception as e:
                logger.error(f"Failed to send notification for tender {notice_id}: {e}")
                self._log_notification(
                    subscription.id,
                    notice_id,
                    self._get_notification_type(subscription),
                    "failed",
                    str(e)
                )

    def _get_notification_type(self, subscription: Subscription) -> str:
        """Get notification type based on subscription settings"""
        if subscription.notify_email and subscription.notify_telegram:
            return "all"
        elif subscription.notify_telegram:
            return "telegram"
        else:
            return "email"

    def _log_notification(
        self,
        subscription_id: int,
        tender_id: str,
        notification_type: str,
        status: str,
        error_message: str = None
    ):
        """Log notification to database"""
        log = NotificationLog(
            subscription_id=subscription_id,
            tender_id=tender_id,
            notification_type=notification_type,
            status=status,
            error_message=error_message
        )

        self.db_session.add(log)
        self.db_session.commit()
