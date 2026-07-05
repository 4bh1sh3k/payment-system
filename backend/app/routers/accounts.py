from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_, desc
from app.core.database import get_db
from app.models.user import User
from app.models.account import Account
from app.models.transaction import Transaction
from app.schemas.account import AccountOut
from app.schemas.transaction import TransactionOut
from app.routers.deps import get_current_user

router = APIRouter(prefix="/accounts", tags=["Accounts"])

@router.get("/me", response_model=List[AccountOut])
def get_my_accounts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    accounts = db.query(Account).filter(Account.user_id == current_user.id).all()
    return accounts

@router.get("/me/transactions", response_model=List[TransactionOut])
def get_my_transactions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    status: Optional[str] = None,
    search: Optional[str] = None
):
    # Fetch user's account IDs
    user_accounts = db.query(Account).filter(Account.user_id == current_user.id).all()
    user_account_ids = [acc.id for acc in user_accounts]
    
    if not user_account_ids:
        return []
        
    # Query transactions that involve user's accounts
    query = db.query(Transaction).filter(
        or_(
            Transaction.sender_account_id.in_(user_account_ids),
            Transaction.receiver_account_id.in_(user_account_ids)
        )
    )
    
    # Filter by transaction status
    if status:
        query = query.filter(Transaction.status == status)
        
    # Search filter (on reference or description)
    if search:
        query = query.filter(
            or_(
                Transaction.reference.ilike(f"%{search}%"),
                Transaction.description.ilike(f"%{search}%")
            )
        )
        
    # Order by creation date descending
    transactions = query.order_by(desc(Transaction.created_at)).offset(offset).limit(limit).all()
    return transactions
