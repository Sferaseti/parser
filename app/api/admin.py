"""
Admin API endpoints for managing notifications and users
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime

from ..database import get_db
from ..models import User, Subscription, EmailSettings, UserPreferences
from ..auth import get_current_active_user
from ..services.email_service import send_notification_email, send_bulk_notifications, generate_tender_excel
from ..services.tender_monitor import search_tenders
from ..services.telegram_service import get_telegram_settings as tg_get_settings, send_telegram_message_detailed, send_telegram_document, format_tender_message, set_webhook, validate_telegram_bot_token

router = APIRouter(prefix="/api/admin", tags=["Admin"])


# Schemas
class NotificationRequest(BaseModel):
    subscription_ids: Optional[List[int]] = None  # If None, send to all active
    test_mode: bool = False  # If True, only log without actually sending


class NotificationResponse(BaseModel):
    total_sent: int
    total_failed: int
    results: List[dict]


class TestEmailRequest(BaseModel):
    email: str
    subscription_name: str = "Test Subscription"
    tender_count: int = 3


class TestSubscriptionExportRequest(BaseModel):
    username: str
    subscription_id: Optional[int] = None
    email: Optional[str] = None


# Dependency to check admin access
def get_admin_user(current_user: User = Depends(get_current_active_user)) -> User:
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user


@router.post("/send-notifications", response_model=NotificationResponse)
async def send_notifications(
    request: NotificationRequest,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """
    Send email notifications for active subscriptions

    Admin-only endpoint that:
    1. Fetches active subscriptions (all or specific IDs)
    2. For each subscription, searches for matching tenders
    3. Sends email with PDF attachment to subscribers
    """
    try:
        # Get subscriptions
        query = db.query(Subscription).join(User).filter(
            Subscription.is_active == True,
            Subscription.notify_email == True,
            User.is_active == True
        )

        if request.subscription_ids:
            query = query.filter(Subscription.id.in_(request.subscription_ids))

        subscriptions = query.all()

        if not subscriptions:
            return NotificationResponse(
                total_sent=0,
                total_failed=0,
                results=[]
            )

        # Search tenders for each subscription
        tender_results = {}
        subscription_data = []

        for sub in subscriptions:
            # Build search criteria from subscription
            search_criteria = {
                'countries': sub.countries if sub.countries else [],
                'cpv_codes': sub.cpv_codes if sub.cpv_codes else [],
                'keywords': sub.keywords if sub.keywords else [],
                'exclude_keywords': sub.exclude_keywords if sub.exclude_keywords else [],
                'min_value': sub.min_value,
                'max_value': sub.max_value,
                'date_from': sub.date_from,
                'date_to': sub.date_to,
            }

            # Search tenders (limit to 50 per subscription)
            tenders = search_tenders(**search_criteria, page_num=1, page_size=50)

            if tenders:
                prefs = db.query(UserPreferences).filter(UserPreferences.user_id == sub.user_id).first()
                resolved_email = sub.notification_email or (prefs.notification_email if (prefs and prefs.notification_email) else sub.user.email)
                tender_results[sub.id] = tenders
                subscription_data.append({
                    'id': sub.id,
                    'name': sub.name,
                    'user_email': resolved_email,
                    'notify_email': sub.notify_email,
                    'filter_info': {
                        'countries': sub.countries or [],
                        'cpv_codes': sub.cpv_codes or [],
                        'keywords': sub.keywords or [],
                        'exclude_keywords': sub.exclude_keywords or [],
                        'min_value': sub.min_value,
                        'max_value': sub.max_value,
                        'date_from': sub.date_from,
                        'date_to': sub.date_to,
                        'delivery_time': sub.delivery_time or '12:00',
                        'delivery_timezone': sub.delivery_timezone or 'UTC',
                    }
                })

        # Send notifications
        if request.test_mode:
            print("[TEST MODE] Would send emails to:")
            for sub_data in subscription_data:
                tender_count = len(tender_results.get(sub_data['id'], []))
                print(f"  - {sub_data['user_email']}: {sub_data['name']} ({tender_count} tenders)")

            return NotificationResponse(
                total_sent=0,
                total_failed=0,
                results=[{
                    'email': sub['user_email'],
                    'subscription': sub['name'],
                    'tender_count': len(tender_results.get(sub['id'], [])),
                    'status': 'test_mode'
                } for sub in subscription_data]
            )

        # Email bulk notifications
        result = await send_bulk_notifications(subscription_data, tender_results)

        # Telegram notifications (per subscription, if enabled and bot configured)
        tg_cfg = tg_get_settings()
        if tg_cfg:
            # naive language selection (default ru)
            lang = "ru"
            for sub in subscriptions:
                if sub.notify_telegram:
                    tenders = tender_results.get(sub.id, [])
                    if not tenders:
                        continue
                    filter_info = {
                        'countries': sub.countries or [],
                        'cpv_codes': sub.cpv_codes or [],
                        'keywords': sub.keywords or [],
                        'exclude_keywords': sub.exclude_keywords or [],
                        'min_value': sub.min_value,
                        'max_value': sub.max_value,
                        'date_from': sub.date_from,
                        'date_to': sub.date_to,
                        'delivery_time': sub.delivery_time or '12:00',
                        'delivery_timezone': sub.delivery_timezone or 'UTC',
                    }
                    text = format_tender_message(sub.name, tenders, lang, filter_info=filter_info)
                    chat_ref = sub.telegram_chat_id or ""
                    if not chat_ref and sub.user and sub.user.username:
                        chat_ref = f"@{sub.user.username}"
                    if chat_ref:
                        tg_text = await send_telegram_message_detailed(chat_ref, text)
                        resolved_chat = tg_text.get("chat_ref", chat_ref)
                        excel_bytes = generate_tender_excel(tenders, sub.name)
                        await send_telegram_document(resolved_chat, excel_bytes, f"TED_Tenders_{sub.id}.xlsx", caption=sub.name)

        return NotificationResponse(
            total_sent=result['total_sent'],
            total_failed=result['total_failed'],
            results=result['results']
        )

    except Exception as e:
        print(f"ERROR in send_notifications: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Failed to send notifications: {str(e)}"
        )


@router.post("/test-email")
async def test_email(
    request: TestEmailRequest,
    admin_user: User = Depends(get_admin_user)
):
    """
    Send a test email with sample tender data

    Admin-only endpoint for testing email configuration
    """
    try:
        # Create sample tender data
        sample_tenders = [
            {
                'notice_id': f'TEST-TENDER-00{i}',
                'title': f'Sample Tender {i}: IT Services and Support',
                'country': 'PL' if i % 2 == 0 else 'DE',
                'value': 150000 + (i * 10000),
                'deadline': '2025-01-15',
                'publication_date': '2024-12-01',
                'cpv_codes': ['72000000', '72200000'],
                'description': 'This is a test tender notification. In a real scenario, this would contain the full tender description with all relevant details about the procurement opportunity.',
                'url': 'https://ted.europa.eu/udl?uri=TED:NOTICE:TEST'
            }
            for i in range(1, request.tender_count + 1)
        ]

        success = await send_notification_email(
            to_email=request.email,
            subscription_name=request.subscription_name,
            tenders=sample_tenders,
            attach_pdf=True,
            filter_info={
                "countries": ["DEU", "POL"],
                "cpv_codes": ["72000000", "72200000"],
                "keywords": ["test", "it services"],
                "exclude_keywords": [],
                "min_value": 100000,
                "max_value": 500000,
                "date_from": "2026-01-01",
                "date_to": "2026-12-31",
                "delivery_time": "12:00",
                "delivery_timezone": "UTC",
            }
        )

        if success:
            return {
                'status': 'success',
                'message': f'Test email sent successfully to {request.email}',
                'tender_count': len(sample_tenders)
            }
        else:
            raise HTTPException(
                status_code=500,
                detail='Failed to send test email. Check server logs and SMTP configuration.'
            )

    except HTTPException:
        raise
    except Exception as e:
        print(f"ERROR in test_email: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Failed to send test email: {str(e)}"
        )


@router.get("/users/{username}/subscriptions")
async def get_user_subscriptions_for_admin(
    username: str,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    subscriptions = db.query(Subscription).filter(Subscription.user_id == user.id).order_by(Subscription.id.asc()).all()
    return [{
        "id": s.id,
        "name": s.name,
        "is_active": s.is_active,
        "delivery_time": s.delivery_time or "12:00",
        "delivery_timezone": s.delivery_timezone or "UTC",
        "notify_email": s.notify_email,
        "notify_telegram": s.notify_telegram
    } for s in subscriptions]


@router.post("/test-subscription-export")
async def test_subscription_export(
    request: TestSubscriptionExportRequest,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.username == request.username).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    query = db.query(Subscription).filter(Subscription.user_id == user.id, Subscription.is_active == True)
    if request.subscription_id is not None:
        query = query.filter(Subscription.id == request.subscription_id)

    subscription = query.order_by(Subscription.id.asc()).first()
    if not subscription:
        raise HTTPException(status_code=404, detail="Active subscription not found")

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

    target_email = request.email or admin_user.email
    sent_ok = await send_notification_email(
        to_email=target_email,
        subscription_name=subscription.name,
        tenders=tenders,
        attach_pdf=True,
        filter_info={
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
    )
    if not sent_ok:
        raise HTTPException(status_code=500, detail="Failed to send subscription export")

    return {
        "status": "success",
        "email": target_email,
        "username": user.username,
        "subscription_id": subscription.id,
        "subscription_name": subscription.name,
        "tenders_count": len(tenders)
    }


@router.get("/subscriptions-summary")
async def get_subscriptions_summary(
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """
    Get summary of all subscriptions for admin overview
    """
    total_subscriptions = db.query(Subscription).count()
    active_subscriptions = db.query(Subscription).filter(Subscription.is_active == True).count()
    email_enabled = db.query(Subscription).filter(
        Subscription.is_active == True,
        Subscription.notify_email == True
    ).count()
    telegram_enabled = db.query(Subscription).filter(
        Subscription.is_active == True,
        Subscription.notify_telegram == True
    ).count()

    return {
        'total_subscriptions': total_subscriptions,
        'active_subscriptions': active_subscriptions,
        'email_notifications_enabled': email_enabled,
        'telegram_notifications_enabled': telegram_enabled
    }


# User Management Endpoints
class UserCreateAdmin(BaseModel):
    email: str
    username: str
    password: str
    company_name: Optional[str] = None
    is_admin: bool = False
    preferred_language: Optional[str] = "en"
    trial_unlocked: bool = False


class UserUpdateAdmin(BaseModel):
    email: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    company_name: Optional[str] = None
    is_active: Optional[bool] = None
    is_admin: Optional[bool] = None
    preferred_language: Optional[str] = None
    trial_unlocked: Optional[bool] = None


class AdminSubscriptionUpdate(BaseModel):
    name: Optional[str] = None
    is_active: Optional[bool] = None
    notify_email: Optional[bool] = None
    notify_telegram: Optional[bool] = None
    notification_email: Optional[str] = None
    telegram_username: Optional[str] = None
    telegram_chat_id: Optional[str] = None
    delivery_time: Optional[str] = None
    delivery_timezone: Optional[str] = None


@router.get("/users")
async def get_all_users(
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Get list of all users"""
    users = db.query(User).all()
    return [{
        'id': u.id,
        'email': u.email,
        'username': u.username,
        'company_name': u.company_name,
        'is_active': u.is_active,
        'is_admin': u.is_admin,
        'trial_unlocked': bool(getattr(u, "trial_unlocked", False)),
        'preferred_language': getattr(u, "preferred_language", "en"),
        'trial_days_left': max(0, 3 - (datetime.utcnow() - u.created_at).days) if u.created_at else 0,
        'created_at': u.created_at.isoformat(),
        'subscriptions_count': len(u.subscriptions)
    } for u in users]


@router.get("/users/{user_id}")
async def get_user_admin_detail(
    user_id: int,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    subscriptions = db.query(Subscription).filter(Subscription.user_id == user_id).order_by(Subscription.id.asc()).all()
    return {
        "id": user.id,
        "email": user.email,
        "username": user.username,
        "company_name": user.company_name,
        "is_active": user.is_active,
        "is_admin": user.is_admin,
        "trial_unlocked": bool(getattr(user, "trial_unlocked", False)),
        "preferred_language": getattr(user, "preferred_language", "en"),
        "trial_days_left": max(0, 3 - (datetime.utcnow() - user.created_at).days) if user.created_at else 0,
        "created_at": user.created_at.isoformat(),
        "subscriptions": [{
            "id": s.id,
            "name": s.name,
            "is_active": s.is_active,
            "countries": s.countries or [],
            "cpv_codes": s.cpv_codes or [],
            "keywords": s.keywords or [],
            "exclude_keywords": s.exclude_keywords or [],
            "min_value": s.min_value,
            "max_value": s.max_value,
            "date_from": s.date_from,
            "date_to": s.date_to,
            "notify_email": s.notify_email,
            "notify_telegram": s.notify_telegram,
            "notification_email": s.notification_email,
            "telegram_username": s.telegram_username,
            "telegram_chat_id": s.telegram_chat_id,
            "delivery_time": s.delivery_time or "12:00",
            "delivery_timezone": s.delivery_timezone or "UTC"
        } for s in subscriptions]
    }


@router.post("/users")
async def create_user_admin(
    user_data: UserCreateAdmin,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Create new user (admin only)"""
    from ..auth import get_password_hash

    # Check if user exists
    if db.query(User).filter(User.email == user_data.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    if db.query(User).filter(User.username == user_data.username).first():
        raise HTTPException(status_code=400, detail="Username already taken")

    # Create user
    new_user = User(
        email=user_data.email,
        username=user_data.username,
        hashed_password=get_password_hash(user_data.password),
        company_name=user_data.company_name,
        is_admin=user_data.is_admin,
        trial_unlocked=user_data.trial_unlocked,
        preferred_language=("ru" if (user_data.preferred_language or "en").lower().startswith("ru") else "en"),
        is_active=True
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {
        'id': new_user.id,
        'email': new_user.email,
        'username': new_user.username,
        'is_admin': new_user.is_admin
    }


@router.put("/users/{user_id}")
async def update_user_admin(
    user_id: int,
    user_data: UserUpdateAdmin,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Update user (admin only)"""
    from ..auth import get_password_hash

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Update fields
    if user_data.email is not None:
        # Check email uniqueness
        existing = db.query(User).filter(User.email == user_data.email, User.id != user_id).first()
        if existing:
            raise HTTPException(status_code=400, detail="Email already registered")
        user.email = user_data.email

    if user_data.username is not None:
        # Check username uniqueness
        existing = db.query(User).filter(User.username == user_data.username, User.id != user_id).first()
        if existing:
            raise HTTPException(status_code=400, detail="Username already taken")
        user.username = user_data.username

    if user_data.password is not None:
        user.hashed_password = get_password_hash(user_data.password)

    if user_data.company_name is not None:
        user.company_name = user_data.company_name

    if user_data.is_active is not None:
        user.is_active = user_data.is_active

    if user_data.is_admin is not None:
        user.is_admin = user_data.is_admin

    if user_data.trial_unlocked is not None:
        user.trial_unlocked = user_data.trial_unlocked
        if user_data.trial_unlocked and user.is_active is False:
            user.is_active = True

    if user_data.preferred_language is not None:
        user.preferred_language = "ru" if str(user_data.preferred_language).lower().startswith("ru") else "en"

    db.commit()
    db.refresh(user)

    return {
        'id': user.id,
        'email': user.email,
        'username': user.username,
        'is_admin': user.is_admin,
        'is_active': user.is_active,
        'trial_unlocked': bool(getattr(user, "trial_unlocked", False)),
        'preferred_language': getattr(user, "preferred_language", "en")
    }


@router.delete("/users/{user_id}")
async def delete_user_admin(
    user_id: int,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Delete user (admin only)"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Prevent deleting yourself
    if user.id == admin_user.id:
        raise HTTPException(status_code=400, detail="Cannot delete yourself")

    db.delete(user)
    db.commit()

    return {"message": "User deleted successfully"}


@router.put("/users/{user_id}/subscriptions/{subscription_id}")
async def update_user_subscription_admin(
    user_id: int,
    subscription_id: int,
    payload: AdminSubscriptionUpdate,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    sub = db.query(Subscription).filter(
        Subscription.id == subscription_id,
        Subscription.user_id == user_id
    ).first()
    if not sub:
        raise HTTPException(status_code=404, detail="Subscription not found")

    data = payload.model_dump(exclude_unset=True)
    if "delivery_time" in data and data["delivery_time"] is not None:
        import re
        if not re.match(r"^\d{2}:\d{2}$", data["delivery_time"]):
            raise HTTPException(status_code=400, detail="delivery_time must be in HH:MM format")
        hh, mm = data["delivery_time"].split(":")
        if not (0 <= int(hh) <= 23 and 0 <= int(mm) <= 59):
            raise HTTPException(status_code=400, detail="delivery_time must be a valid 24h time")
    for field, value in data.items():
        setattr(sub, field, value)
    if not sub.delivery_time:
        sub.delivery_time = "12:00"
    if not sub.delivery_timezone:
        sub.delivery_timezone = "UTC"
    db.commit()
    db.refresh(sub)
    return {
        "id": sub.id,
        "name": sub.name,
        "is_active": sub.is_active,
        "notify_email": sub.notify_email,
        "notify_telegram": sub.notify_telegram,
        "notification_email": sub.notification_email,
        "telegram_username": sub.telegram_username,
        "telegram_chat_id": sub.telegram_chat_id,
        "delivery_time": sub.delivery_time,
        "delivery_timezone": sub.delivery_timezone
    }


@router.delete("/users/{user_id}/subscriptions/{subscription_id}")
async def delete_user_subscription_admin(
    user_id: int,
    subscription_id: int,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    sub = db.query(Subscription).filter(
        Subscription.id == subscription_id,
        Subscription.user_id == user_id
    ).first()
    if not sub:
        raise HTTPException(status_code=404, detail="Subscription not found")
    db.delete(sub)
    db.commit()
    return {"message": "Subscription deleted"}


# Email Settings Management
class EmailSettingsCreate(BaseModel):
    smtp_server: str
    smtp_port: int
    smtp_username: str
    smtp_password: str
    from_email: str
    from_name: Optional[str] = None


class EmailSettingsResponse(BaseModel):
    id: int
    smtp_server: str
    smtp_port: int
    smtp_username: str
    smtp_password: str  # In production, you might want to mask this
    from_email: str
    from_name: Optional[str]
    is_active: bool


@router.get("/email-settings")
async def get_email_settings(
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Get current email settings"""
    settings = db.query(EmailSettings).filter(EmailSettings.is_active == True).first()

    if not settings:
        return {
            "configured": False,
            "message": "Email settings not configured yet"
        }

    return {
        "configured": True,
        "settings": {
            "id": settings.id,
            "smtp_server": settings.smtp_server,
            "smtp_port": settings.smtp_port,
            "smtp_username": settings.smtp_username,
            "smtp_password": "***hidden***",  # Don't send password to frontend
            "from_email": settings.from_email,
            "from_name": settings.from_name,
            "is_active": settings.is_active
        }
    }


@router.post("/email-settings")
async def create_or_update_email_settings(
    settings_data: EmailSettingsCreate,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Create or update email settings"""
    # Deactivate all existing settings
    db.query(EmailSettings).update({"is_active": False})

    # Create new settings
    new_settings = EmailSettings(
        smtp_server=settings_data.smtp_server,
        smtp_port=settings_data.smtp_port,
        smtp_username=settings_data.smtp_username,
        smtp_password=settings_data.smtp_password,
        from_email=settings_data.from_email,
        from_name=settings_data.from_name,
        is_active=True
    )

    db.add(new_settings)
    db.commit()
    db.refresh(new_settings)

    return {
        "message": "Email settings saved successfully",
        "id": new_settings.id
    }


@router.delete("/email-settings")
async def delete_email_settings(
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Delete email settings"""
    settings = db.query(EmailSettings).filter(EmailSettings.is_active == True).first()

    if not settings:
        raise HTTPException(status_code=404, detail="No active email settings found")

    db.delete(settings)
    db.commit()

    return {"message": "Email settings deleted successfully"}

# Telegram Settings Management
class TelegramSettingsCreate(BaseModel):
    bot_username: str
    bot_token: str


@router.get("/telegram-settings")
async def get_telegram_settings_admin(
    admin_user: User = Depends(get_admin_user),
):
    cfg = tg_get_settings()
    if not cfg:
        return {"configured": False, "message": "Telegram bot not configured"}
    return {"configured": True, "settings": cfg}


@router.post("/telegram-settings")
async def set_telegram_settings_admin(
    data: TelegramSettingsCreate,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    from ..models import TelegramSettings
    validation = await validate_telegram_bot_token(data.bot_token)
    if not validation.get("ok"):
        raise HTTPException(status_code=400, detail=f"Telegram token error: {validation.get('error')}")

    db.query(TelegramSettings).update({"is_active": False})
    settings = TelegramSettings(
        bot_username=data.bot_username,
        bot_token=data.bot_token,
        is_active=True
    )
    db.add(settings)
    db.commit()
    db.refresh(settings)
    return {"message": "Telegram settings saved", "id": settings.id}


@router.post("/telegram-set-webhook")
async def telegram_set_webhook(
    webhook_url: str,
    admin_user: User = Depends(get_admin_user),
):
    ok = await set_webhook(webhook_url)
    return {"status": "ok" if ok else "failed"}


class TelegramTestRequest(BaseModel):
    chat_ref: str  # numeric chat id or @username
    subscription_name: str = "Test Telegram"
    tender_count: int = 3
    lang: str = "ru"


@router.post("/telegram-test")
async def telegram_test_send(
    req: TelegramTestRequest,
    admin_user: User = Depends(get_admin_user)
):
    tenders = [{
        'title': f'Test Tender {i}',
        'buyer_country': 'DEU',
        'deadline': '2026-03-31',
        'url': 'https://ted.europa.eu/',
    } for i in range(1, req.tender_count + 1)]
    test_filter_info = {
        "countries": ["DEU"],
        "cpv_codes": ["72000000"],
        "keywords": ["test"],
        "exclude_keywords": [],
        "min_value": None,
        "max_value": None,
        "date_from": None,
        "date_to": None,
        "delivery_time": "12:00",
        "delivery_timezone": "UTC",
    }
    text = format_tender_message(req.subscription_name, tenders, req.lang, filter_info=test_filter_info)
    result = await send_telegram_message_detailed(req.chat_ref, text)
    file_sent = False
    if result.get("ok"):
        excel_bytes = generate_tender_excel(tenders, req.subscription_name)
        file_sent = await send_telegram_document(
            result.get("chat_ref", req.chat_ref),
            excel_bytes,
            "telegram_test_tenders.xlsx",
            caption=f"Telegram test export: {req.subscription_name}"
        )
    return {
        "status": "ok" if result.get("ok") else "failed",
        "chat_ref": result.get("chat_ref", req.chat_ref),
        "detail": result.get("error"),
        "file_sent": file_sent
    }


class DeliverySelfTestRequest(BaseModel):
    email: Optional[str] = None
    chat_ref: Optional[str] = None
    lang: str = "ru"


@router.post("/delivery-self-test")
async def delivery_self_test(
    req: DeliverySelfTestRequest,
    admin_user: User = Depends(get_admin_user)
):
    email_target = req.email
    telegram_target = req.chat_ref
    if not email_target and not telegram_target:
        email_target = admin_user.email
    if not email_target and not telegram_target:
        raise HTTPException(status_code=400, detail="Email or Telegram target is required")

    sample_tenders = [{
        'notice_id': 'SELF-TEST-001',
        'title': 'Self test tender notification',
        'country': 'DE',
        'value': 100000,
        'deadline': '2026-12-31',
        'publication_date': '2026-01-01',
        'cpv_codes': ['72000000'],
        'description': 'Self delivery check for admin account.',
        'url': 'https://ted.europa.eu/'
    }]

    email_ok = None
    telegram_ok = None
    telegram_file_ok = None

    if email_target:
        email_ok = await send_notification_email(
            to_email=email_target,
            subscription_name='Self delivery test',
            tenders=sample_tenders,
            attach_pdf=True,
            filter_info={
                "countries": ["DEU"],
                "cpv_codes": ["72000000"],
                "keywords": ["self-test"],
                "exclude_keywords": [],
                "min_value": None,
                "max_value": None,
                "date_from": None,
                "date_to": None,
                "delivery_time": "12:00",
                "delivery_timezone": "UTC",
            }
        )

    if telegram_target:
        message = format_tender_message(
            'Self delivery test',
            sample_tenders,
            req.lang,
            filter_info={
                "countries": ["DEU"],
                "cpv_codes": ["72000000"],
                "keywords": ["self-test"],
                "exclude_keywords": [],
                "min_value": None,
                "max_value": None,
                "date_from": None,
                "date_to": None,
                "delivery_time": "12:00",
                "delivery_timezone": "UTC",
            }
        )
        telegram_result = await send_telegram_message_detailed(telegram_target, message)
        telegram_ok = telegram_result.get("ok")
        telegram_target = telegram_result.get("chat_ref", telegram_target)
        telegram_detail = telegram_result.get("error")
        if telegram_ok:
            excel_bytes = generate_tender_excel(sample_tenders, "Self delivery test")
            telegram_file_ok = await send_telegram_document(
                telegram_target,
                excel_bytes,
                "self_delivery_test.xlsx",
                caption="Self delivery test export"
            )
    else:
        telegram_detail = None

    return {
        "status": "ok",
        "email": {"target": email_target, "sent": email_ok} if email_target else None,
        "telegram": {"target": telegram_target, "sent": telegram_ok, "file_sent": telegram_file_ok, "detail": telegram_detail} if telegram_target else None
    }
