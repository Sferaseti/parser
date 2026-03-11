from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import Optional

from ..database import get_db
from ..models import UserPreferences, User
from ..auth import get_current_active_user

router = APIRouter(prefix="/api/user-settings", tags=["UserSettings"])


class UserSettingsSchema(BaseModel):
    notify_email: bool = True
    notification_email: Optional[EmailStr] = None
    notify_telegram: bool = False
    telegram_username: Optional[str] = None
    delivery_time: Optional[str] = None       # HH:MM
    delivery_timezone: Optional[str] = None   # IANA tz
    attach_excel_email: bool = True
    attach_pdf_email: bool = True

    class Config:
        from_attributes = True


@router.get("/", response_model=UserSettingsSchema)
def get_user_settings(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get current user's delivery settings"""
    prefs = db.query(UserPreferences).filter(UserPreferences.user_id == current_user.id).first()
    if not prefs:
        return UserSettingsSchema(
            notify_email=True,
            notification_email=current_user.email,
            notify_telegram=False,
            telegram_username=None,
            delivery_time=None,
            delivery_timezone=None,
            attach_excel_email=True,
            attach_pdf_email=True,
        )
    return prefs


@router.put("/", response_model=UserSettingsSchema)
def update_user_settings(
    settings: UserSettingsSchema,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update current user's delivery settings"""
    # Basic validation for time
    if settings.delivery_time is not None:
        import re
        if not re.match(r"^\d{2}:\d{2}$", settings.delivery_time):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="delivery_time must be in HH:MM format"
            )

    prefs = db.query(UserPreferences).filter(UserPreferences.user_id == current_user.id).first()
    if not prefs:
        prefs = UserPreferences(user_id=current_user.id)
        db.add(prefs)

    for field, value in settings.model_dump().items():
        setattr(prefs, field, value)

    db.commit()
    db.refresh(prefs)
    return prefs

