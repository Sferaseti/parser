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
                    "value": "ND,PD,publication-number,notice-title,buyer-name,form-type"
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

        # Initialize parser
        parser = TEDParser(config_dict=config)

        # Get tenders
        tenders = parser.get_all_notices(max_pages=1)

        return tenders or []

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
