"""
Subscription management API endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional, Tuple

from ..database import get_db
from ..models import User, Subscription, UserPreferences
from ..schemas import SubscriptionCreate, SubscriptionUpdate, SubscriptionResponse
from ..auth import get_current_active_user
from ..services.tender_monitor import search_tenders
from ..services.email_service import send_notification_email, generate_tender_excel
from ..services.telegram_service import send_telegram_message_detailed, send_telegram_document_detailed, format_tender_message

router = APIRouter(prefix="/api/subscriptions", tags=["Subscriptions"])

DEFAULT_DELIVERY_TIME = "12:00"
DEFAULT_DELIVERY_TZ = "UTC"


def _normalize_delivery(delivery_time: Optional[str], delivery_timezone: Optional[str]) -> Tuple[str, str]:
    time_value = (delivery_time or "").strip() or DEFAULT_DELIVERY_TIME
    tz_value = (delivery_timezone or "").strip() or DEFAULT_DELIVERY_TZ
    return time_value, tz_value


@router.post("/", response_model=SubscriptionResponse, status_code=status.HTTP_201_CREATED)
def create_subscription(
    subscription: SubscriptionCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Create new subscription/filter"""
    try:
        print(f"Creating subscription for user {current_user.id}: {subscription.model_dump()}")
        delivery_time, delivery_timezone = _normalize_delivery(
            subscription.delivery_time,
            subscription.delivery_timezone
        )

        db_subscription = Subscription(
            user_id=current_user.id,
            name=subscription.name,
            countries=subscription.countries,
            cpv_codes=subscription.cpv_codes,
            keywords=subscription.keywords,
            exclude_keywords=subscription.exclude_keywords,
            min_value=subscription.min_value,
            max_value=subscription.max_value,
            date_from=subscription.date_from,
            date_to=subscription.date_to,
            notify_email=subscription.notify_email,
            notify_telegram=subscription.notify_telegram,
            telegram_chat_id=subscription.telegram_chat_id,
            notification_email=subscription.notification_email,
            telegram_username=subscription.telegram_username,
            delivery_time=delivery_time,
            delivery_timezone=delivery_timezone
        )

        db.add(db_subscription)
        db.commit()
        db.refresh(db_subscription)

        print(f"Subscription created successfully: {db_subscription.id}")
        return db_subscription
    except Exception as e:
        print(f"ERROR creating subscription: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to create subscription: {str(e)}")


@router.get("/", response_model=List[SubscriptionResponse])
def list_subscriptions(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get all subscriptions for current user"""
    subscriptions = db.query(Subscription).filter(
        Subscription.user_id == current_user.id
    ).all()
    for sub in subscriptions:
        sub.delivery_time, sub.delivery_timezone = _normalize_delivery(sub.delivery_time, sub.delivery_timezone)

    return subscriptions


@router.get("/{subscription_id}", response_model=SubscriptionResponse)
def get_subscription(
    subscription_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get subscription by ID"""
    subscription = db.query(Subscription).filter(
        Subscription.id == subscription_id,
        Subscription.user_id == current_user.id
    ).first()

    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Subscription not found"
        )

    subscription.delivery_time, subscription.delivery_timezone = _normalize_delivery(
        subscription.delivery_time,
        subscription.delivery_timezone
    )
    return subscription


@router.put("/{subscription_id}", response_model=SubscriptionResponse)
def update_subscription(
    subscription_id: int,
    subscription_update: SubscriptionUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update subscription"""
    subscription = db.query(Subscription).filter(
        Subscription.id == subscription_id,
        Subscription.user_id == current_user.id
    ).first()

    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Subscription not found"
        )

    # Update fields
    update_data = subscription_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(subscription, field, value)
    subscription.delivery_time, subscription.delivery_timezone = _normalize_delivery(
        subscription.delivery_time,
        subscription.delivery_timezone
    )

    db.commit()
    db.refresh(subscription)

    return subscription


@router.post("/{subscription_id}/send-now")
async def send_subscription_now(
    subscription_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    subscription = db.query(Subscription).filter(
        Subscription.id == subscription_id,
        Subscription.user_id == current_user.id
    ).first()

    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Subscription not found"
        )

    search_criteria = {
        'countries': subscription.countries if subscription.countries else [],
        'cpv_codes': subscription.cpv_codes if subscription.cpv_codes else [],
        'keywords': subscription.keywords if subscription.keywords else [],
        'exclude_keywords': subscription.exclude_keywords if subscription.exclude_keywords else [],
        'min_value': subscription.min_value,
        'max_value': subscription.max_value,
        'date_from': subscription.date_from,
        'date_to': subscription.date_to,
    }
    tenders = search_tenders(**search_criteria, page_num=1, page_size=100)
    if not tenders:
        tenders = [{
            'notice_id': 'NO-RESULTS',
            'title': f'No tenders found for subscription "{subscription.name}"',
            'country': '',
            'value': '',
            'deadline': '',
            'publication_date': '',
            'cpv_codes': [],
            'description': 'Search executed successfully but no tenders matched the subscription filters.',
            'url': ''
        }]

    prefs = db.query(UserPreferences).filter(UserPreferences.user_id == current_user.id).first()
    email_target = subscription.notification_email or (prefs.notification_email if (prefs and prefs.notification_email) else current_user.email)
    telegram_target = subscription.telegram_chat_id or subscription.telegram_username or (prefs.telegram_username if prefs else None)
    use_email = subscription.notify_email if subscription.notify_email is not None else (prefs.notify_email if prefs else True)
    use_telegram = subscription.notify_telegram if subscription.notify_telegram is not None else (prefs.notify_telegram if prefs else False)

    email_sent = None
    telegram_sent = None
    telegram_file_sent = None
    telegram_detail = None
    filter_info = {
        "countries": subscription.countries or [],
        "cpv_codes": subscription.cpv_codes or [],
        "keywords": subscription.keywords or [],
        "exclude_keywords": subscription.exclude_keywords or [],
        "min_value": subscription.min_value,
        "max_value": subscription.max_value,
        "date_from": subscription.date_from,
        "date_to": subscription.date_to,
        "delivery_time": subscription.delivery_time or "12:00",
        "delivery_timezone": subscription.delivery_timezone or "UTC",
    }

    if use_email and email_target:
        email_sent = await send_notification_email(
            to_email=email_target,
            subscription_name=subscription.name,
            tenders=tenders,
            attach_pdf=True,
            filter_info=filter_info
        )

    if use_telegram and telegram_target:
        message = format_tender_message(subscription.name, tenders, "ru", filter_info=filter_info)
        telegram_result = await send_telegram_message_detailed(telegram_target, message)
        telegram_sent = telegram_result.get("ok")
        telegram_target = telegram_result.get("chat_ref", telegram_target)
        telegram_detail = telegram_result.get("error")
        if telegram_sent:
            excel_bytes = generate_tender_excel(tenders, subscription.name)
            excel_filename = f"TED_Tenders_{subscription.id}.xlsx"
            telegram_file_result = await send_telegram_document_detailed(
                telegram_target,
                excel_bytes,
                excel_filename,
                caption=f"Tenders for {subscription.name}"
            )
            telegram_file_sent = telegram_file_result.get("ok")
            telegram_target = telegram_file_result.get("chat_ref", telegram_target)
            if telegram_file_result.get("error"):
                telegram_detail = telegram_file_result.get("error")

    if email_sent is False and telegram_sent is False and telegram_file_sent is False:
        raise HTTPException(status_code=500, detail="Failed to send notification now")

    telegram_result = None
    if use_telegram and telegram_target:
        telegram_result = {"target": telegram_target, "sent": telegram_sent, "file_sent": telegram_file_sent, "detail": telegram_detail}

    return {
        "status": "success",
        "subscription_id": subscription.id,
        "subscription_name": subscription.name,
        "tenders_count": len(tenders),
        "email": {"target": email_target, "sent": email_sent} if email_target else None,
        "telegram": telegram_result
    }


@router.delete("/{subscription_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_subscription(
    subscription_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Delete subscription"""
    subscription = db.query(Subscription).filter(
        Subscription.id == subscription_id,
        Subscription.user_id == current_user.id
    ).first()

    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Subscription not found"
        )

    db.delete(subscription)
    db.commit()

    return None
