"""
Subscription management API endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from ..database import get_db
from ..models import User, Subscription
from ..schemas import SubscriptionCreate, SubscriptionUpdate, SubscriptionResponse
from ..auth import get_current_active_user

router = APIRouter(prefix="/api/subscriptions", tags=["Subscriptions"])


@router.post("/", response_model=SubscriptionResponse, status_code=status.HTTP_201_CREATED)
def create_subscription(
    subscription: SubscriptionCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Create new subscription/filter"""
    try:
        print(f"Creating subscription for user {current_user.id}: {subscription.model_dump()}")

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
            telegram_chat_id=subscription.telegram_chat_id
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

    db.commit()
    db.refresh(subscription)

    return subscription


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
