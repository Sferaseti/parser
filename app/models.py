"""
Database models for SaaS platform
"""

from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, JSON, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()


class User(Base):
    """User model"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    username = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    company_name = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    subscriptions = relationship("Subscription", back_populates="user", cascade="all, delete-orphan")


class EmailSettings(Base):
    """Email SMTP settings model"""
    __tablename__ = "email_settings"

    id = Column(Integer, primary_key=True, index=True)
    smtp_server = Column(String, nullable=False)  # e.g., smtp.gmail.com
    smtp_port = Column(Integer, nullable=False)   # e.g., 587
    smtp_username = Column(String, nullable=False)  # Email address
    smtp_password = Column(String, nullable=False)  # App password
    from_email = Column(String, nullable=False)  # Sender email
    from_name = Column(String, nullable=True)    # Sender name
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Subscription(Base):
    """Subscription/Filter model"""
    __tablename__ = "subscriptions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)  # Subscription name
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Filter configuration (JSON)
    countries = Column(JSON, default=list)  # ["DEU", "FRA"]
    cpv_codes = Column(JSON, default=list)  # ["48000000"]
    keywords = Column(JSON, default=list)   # ["software"]
    exclude_keywords = Column(JSON, default=list)
    min_value = Column(Integer, nullable=True)
    max_value = Column(Integer, nullable=True)
    date_from = Column(String, nullable=True)  # YYYY-MM-DD format
    date_to = Column(String, nullable=True)    # YYYY-MM-DD format

    # Notification settings
    notify_email = Column(Boolean, default=True)
    notify_telegram = Column(Boolean, default=False)
    telegram_chat_id = Column(String, nullable=True)

    # Relationships
    user = relationship("User", back_populates="subscriptions")
    notifications = relationship("NotificationLog", back_populates="subscription", cascade="all, delete-orphan")


class NotificationLog(Base):
    """Log of sent notifications"""
    __tablename__ = "notification_logs"

    id = Column(Integer, primary_key=True, index=True)
    subscription_id = Column(Integer, ForeignKey("subscriptions.id"), nullable=False)
    tender_id = Column(String, nullable=False)  # Notice ID from TED
    sent_at = Column(DateTime, default=datetime.utcnow)
    notification_type = Column(String)  # email, telegram
    status = Column(String)  # sent, failed
    error_message = Column(Text, nullable=True)

    # Relationships
    subscription = relationship("Subscription", back_populates="notifications")
