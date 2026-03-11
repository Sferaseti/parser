"""
Pydantic schemas for API validation
"""

from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional
from datetime import datetime


class UserCreate(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)
    company_name: Optional[str] = None
    preferred_language: Optional[str] = "en"


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: int
    email: str
    username: str
    is_active: bool
    is_admin: bool
    trial_unlocked: bool
    preferred_language: Optional[str]
    company_name: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str


class SubscriptionCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    countries: List[str] = Field(default_factory=list)
    cpv_codes: List[str] = Field(default_factory=list)
    keywords: List[str] = Field(default_factory=list)
    exclude_keywords: List[str] = Field(default_factory=list)
    min_value: Optional[int] = None
    max_value: Optional[int] = None
    date_from: Optional[str] = None  # YYYY-MM-DD format
    date_to: Optional[str] = None    # YYYY-MM-DD format
    notify_email: bool = True
    notify_telegram: bool = False
    telegram_chat_id: Optional[str] = None
    notification_email: Optional[EmailStr] = None
    telegram_username: Optional[str] = None
    delivery_time: Optional[str] = None        # HH:MM
    delivery_timezone: Optional[str] = None    # IANA tz


class SubscriptionUpdate(BaseModel):
    name: Optional[str] = None
    countries: Optional[List[str]] = None
    cpv_codes: Optional[List[str]] = None
    keywords: Optional[List[str]] = None
    exclude_keywords: Optional[List[str]] = None
    min_value: Optional[int] = None
    max_value: Optional[int] = None
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    is_active: Optional[bool] = None
    notify_email: Optional[bool] = None
    notify_telegram: Optional[bool] = None
    telegram_chat_id: Optional[str] = None
    notification_email: Optional[EmailStr] = None
    telegram_username: Optional[str] = None
    delivery_time: Optional[str] = None
    delivery_timezone: Optional[str] = None


class SubscriptionResponse(BaseModel):
    id: int
    user_id: int
    name: str
    is_active: bool
    created_at: datetime
    countries: List[str]
    cpv_codes: List[str]
    keywords: List[str]
    exclude_keywords: List[str]
    min_value: Optional[int]
    max_value: Optional[int]
    date_from: Optional[str]
    date_to: Optional[str]
    notify_email: bool
    notify_telegram: bool
    telegram_chat_id: Optional[str]
    notification_email: Optional[str]
    telegram_username: Optional[str]
    delivery_time: Optional[str]
    delivery_timezone: Optional[str]

    class Config:
        from_attributes = True


class TenderResponse(BaseModel):
    notice_id: str
    publication_date: str
    title: Optional[str]
    buyer_name: Optional[str]
    link: str
