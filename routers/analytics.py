from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from database import get_db
from models import Transaction, User
from auth_utils import get_current_user


router = APIRouter(prefix="/analytics", tags=["Analytics"])


# ------------------------
# TOTAL SPENDING SUMMARY
# ------------------------
@router.get("/summary")
def summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    total_spent = db.query(func.sum(Transaction.amount))\
                    .filter(Transaction.user_id == current_user.id)\
                    .scalar()

    return {
        "message": "Analytics summary",
        "total_spent": total_spent if total_spent else 0
    }


# ------------------------
# CATEGORY BREAKDOWN
# ------------------------
@router.get("/category-breakdown")
def category_breakdown(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = db.query(Transaction.category, func.sum(Transaction.amount))\
               .filter(Transaction.user_id == current_user.id)\
               .group_by(Transaction.category).all()

    breakdown = {category: total for category, total in result}

    return {
        "message": "Spending by category",
        "breakdown": breakdown
    }


# ------------------------
# MONTHLY REPORT (Trend)
# ------------------------
@router.get("/monthly")
def monthly_report(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = db.query(
        func.strftime('%Y-%m', Transaction.transaction_date),
        func.sum(Transaction.amount)
    ).filter(
        Transaction.user_id == current_user.id
    ).group_by(
        func.strftime('%Y-%m', Transaction.transaction_date)
    ).all()

    monthly_data = {month: total for month, total in result}

    return {
        "message": "Monthly spending trend",
        "trend": monthly_data
    }

