"""
Admin API endpoints for managing notifications and users
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel

from ..database import get_db
from ..models import User, Subscription, EmailSettings
from ..auth import get_current_active_user
from ..services.email_service import send_notification_email, send_bulk_notifications
from ..services.tender_monitor import search_tenders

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
                tender_results[sub.id] = tenders
                subscription_data.append({
                    'id': sub.id,
                    'name': sub.name,
                    'user_email': sub.user.email,
                    'notify_email': sub.notify_email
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

        result = await send_bulk_notifications(subscription_data, tender_results)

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
            attach_pdf=True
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

    except Exception as e:
        print(f"ERROR in test_email: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Failed to send test email: {str(e)}"
        )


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


class UserUpdateAdmin(BaseModel):
    email: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    company_name: Optional[str] = None
    is_active: Optional[bool] = None
    is_admin: Optional[bool] = None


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
        'created_at': u.created_at.isoformat(),
        'subscriptions_count': len(u.subscriptions)
    } for u in users]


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

    db.commit()
    db.refresh(user)

    return {
        'id': user.id,
        'email': user.email,
        'username': user.username,
        'is_admin': user.is_admin,
        'is_active': user.is_active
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
