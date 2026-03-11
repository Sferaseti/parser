"""
Authentication API endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta, datetime

from ..database import get_db
from ..models import User
from ..schemas import UserCreate, UserResponse, Token, UserLogin
from ..auth import (
    verify_password,
    get_password_hash,
    create_access_token,
    ACCESS_TOKEN_EXPIRE_MINUTES,
    get_current_active_user
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
SUPPORT_EMAIL = "office@eutends.com"


def _lang(user: User) -> str:
    lang = (getattr(user, "preferred_language", None) or "en").lower()
    return "ru" if lang.startswith("ru") else "en"


def _trial_error_message(user: User) -> str:
    if _lang(user) == "ru":
        return f"Пробный период 3 дня завершён. Доступ временно заблокирован. Напишите в поддержку: {SUPPORT_EMAIL}"
    return f"Your 3-day trial has expired. Access is temporarily blocked. Contact support: {SUPPORT_EMAIL}"


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(user: UserCreate, db: Session = Depends(get_db)):
    """Register new user"""
    # Check if user already exists
    if db.query(User).filter(User.email == user.email).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    if db.query(User).filter(User.username == user.username).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken"
        )

    # Create new user
    db_user = User(
        email=user.email,
        username=user.username,
        hashed_password=get_password_hash(user.password),
        company_name=user.company_name,
        is_admin=False,
        trial_unlocked=False,
        preferred_language=("ru" if (user.preferred_language or "en").lower().startswith("ru") else "en")
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    return db_user


@router.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Login and get access token"""
    user = db.query(User).filter(User.username == form_data.username).first()

    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=_trial_error_message(user) if not user.is_admin and not user.trial_unlocked else ("Inactive user" if _lang(user) == "en" else "Пользователь деактивирован")
        )

    trial_days = 3
    if not user.is_admin and not user.trial_unlocked and user.created_at:
        trial_end = user.created_at + timedelta(days=trial_days)
        if datetime.utcnow() > trial_end:
            user.is_active = False
            db.add(user)
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=_trial_error_message(user)
            )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user" if _lang(user) == "en" else "Пользователь деактивирован"
        )

    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )

    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me", response_model=UserResponse)
def read_users_me(current_user: User = Depends(get_current_active_user)):
    """Get current user info"""
    return current_user
