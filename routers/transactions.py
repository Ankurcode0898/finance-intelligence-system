from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
import io

from database import get_db
from models import Transaction, User
from schemas import TransactionCreate
from auth_utils import get_current_user

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

router = APIRouter(
    prefix="/transactions",
    tags=["Transactions"]
)

# =====================================================
# CREATE TRANSACTION
# =====================================================
@router.post("/")
def create_transaction(
    transaction: TransactionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    new_tx = Transaction(
        **transaction.model_dump(),
        user_id=current_user.id
    )

    db.add(new_tx)
    db.commit()
    db.refresh(new_tx)

    return {
        "message": "Transaction created successfully",
        "transaction": new_tx
    }


# =====================================================
# GET ALL TRANSACTIONS
# =====================================================
@router.get("/")
def get_transactions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    transactions = (
        db.query(Transaction)
        .filter(Transaction.user_id == current_user.id)
        .all()
    )

    return {
        "message": "Transactions fetched successfully",
        "count": len(transactions),
        "transactions": transactions
    }


# =====================================================
# UPDATE TRANSACTION
# =====================================================
@router.put("/{transaction_id}")
def update_transaction(
    transaction_id: int,
    transaction_data: TransactionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    transaction = (
        db.query(Transaction)
        .filter(
            Transaction.id == transaction_id,
            Transaction.user_id == current_user.id
        )
        .first()
    )

    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")

    for key, value in transaction_data.model_dump(exclude_unset=True).items():
        setattr(transaction, key, value)

    db.commit()
    db.refresh(transaction)

    return {
        "message": "Transaction updated successfully",
        "transaction": transaction
    }


# =====================================================
# DELETE TRANSACTION
# =====================================================
@router.delete("/{transaction_id}")
def delete_transaction(
    transaction_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    transaction = (
        db.query(Transaction)
        .filter(
            Transaction.id == transaction_id,
            Transaction.user_id == current_user.id
        )
        .first()
    )

    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")

    db.delete(transaction)
    db.commit()

    return {
        "message": "Transaction deleted successfully",
        "transaction_id": transaction_id
    }


# =====================================================
# USER PROFILE + ANALYTICS PDF EXPORT
# =====================================================
@router.get("/export/profile-report/pdf")
def export_profile_analytics_pdf(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    transactions = (
        db.query(Transaction)
        .filter(Transaction.user_id == current_user.id)
        .all()
    )

    if not transactions:
        raise HTTPException(status_code=404, detail="No transactions found")

    # --------- ANALYTICS ----------
    total_transactions = len(transactions)
    total_spent = sum(tx.amount for tx in transactions)
    avg_spent = round(total_spent / total_transactions, 2)

    highest_tx = max(transactions, key=lambda t: t.amount)
    latest_tx = max(transactions, key=lambda t: t.transaction_date or "")

    category_summary = (
        db.query(Transaction.category, func.sum(Transaction.amount))
        .filter(Transaction.user_id == current_user.id)
        .group_by(Transaction.category)
        .all()
    )

    # --------- PDF ----------
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)

    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(50, 750, "Finance Intelligence System")
    pdf.drawString(50, 725, "User Profile & Analytics Report")

    pdf.setFont("Helvetica", 12)
    y = 690

    pdf.drawString(50, y, f"User Email: {current_user.email}")
    y -= 25
    pdf.drawString(50, y, f"Total Transactions: {total_transactions}")
    y -= 20
    pdf.drawString(50, y, f"Total Amount Spent: ₹{total_spent}")
    y -= 20
    pdf.drawString(50, y, f"Average Transaction: ₹{avg_spent}")
    y -= 30

    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(50, y, "Analytics Summary")
    y -= 25
    pdf.setFont("Helvetica", 11)

    pdf.drawString(
        50, y,
        f"Highest Transaction: ₹{highest_tx.amount} ({highest_tx.category})"
    )
    y -= 20
    pdf.drawString(
        50, y,
        f"Latest Transaction Date: {latest_tx.transaction_date}"
    )
    y -= 30

    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(50, y, "Category-wise Spending")
    y -= 20
    pdf.setFont("Helvetica", 11)

    for category, amount in category_summary:
        pdf.drawString(60, y, f"{category}: ₹{amount}")
        y -= 18

        if y < 50:
            pdf.showPage()
            pdf.setFont("Helvetica", 11)
            y = 750

    pdf.save()
    buffer.seek(0)

    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={
            "Content-Disposition": "attachment; filename=user_profile_analytics.pdf"
        }
    )
