import random
import string
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Request, BackgroundTasks
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import get_db
from app.core.security import get_password_hash, verify_password, create_access_token, create_refresh_token, verify_token
from app.models.user import User
from app.models.account import Account
from app.models.ledger import LedgerEntry
from app.schemas.user import UserCreate, UserOut, Token, LoginRequest
from app.routers.deps import get_current_user
from app.tasks.tasks import log_audit_event_task
from app.services.fraud import FraudDetectionService
from decimal import Decimal

router = APIRouter(prefix="/auth", tags=["Authentication"])

def generate_account_number() -> str:
    return "GS-" + "".join(random.choices(string.digits, k=8))

@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(
    user_in: UserCreate, 
    background_tasks: BackgroundTasks,
    request: Request,
    db: Session = Depends(get_db)
):
    # Check if user already exists
    existing_user = db.query(User).filter(User.email == user_in.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email address already exists"
        )
    
    # Check if it's the very first user; if so, make them an admin automatically
    user_count = db.query(User).count()
    role = "admin" if user_count == 0 else "user"
    
    # Create user
    hashed_password = get_password_hash(user_in.password)
    user = User(
        email=user_in.email,
        hashed_password=hashed_password,
        full_name=user_in.full_name,
        role=role
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    # Create default account for user with starting funds of $1000.00
    account_number = generate_account_number()
    # Check uniqueness
    while db.query(Account).filter(Account.account_number == account_number).first():
        account_number = generate_account_number()
        
    initial_balance = Decimal("1000.0000")
    account = Account(
        user_id=user.id,
        account_number=account_number,
        balance=initial_balance,
        currency="USD"
    )
    db.add(account)
    db.commit()
    db.refresh(account)
    
    # Create opening balance credit ledger entry
    ledger_entry = LedgerEntry(
        transaction_id="SYSTEM-OPENING",  # Special system reference
        account_id=account.id,
        entry_type="CREDIT",
        amount=initial_balance
    )
    db.add(ledger_entry)
    db.commit()
    
    # Log audit event
    ip_addr = request.client.host if request.client else "unknown"
    background_tasks.add_task(
        log_audit_event_task,
        action="REGISTER_SUCCESS",
        user_id=user.id,
        details={"email": user.email, "role": user.role, "account_number": account_number},
        ip_address=ip_addr
    )
    
    return user

@router.post("/login", response_model=Token)
def login(
    login_in: LoginRequest,
    background_tasks: BackgroundTasks,
    request: Request,
    db: Session = Depends(get_db)
):
    ip_addr = request.client.host if request.client else "unknown"
    
    # Brute-force validation check
    if FraudDetectionService.check_brute_force_login(db, login_in.email):
        # Log audit log
        background_tasks.add_task(
            log_audit_event_task,
            action="ACCOUNT_LOCKED_ATTEMPT",
            details={"email": login_in.email, "message": "Brute-force login protection triggered"},
            ip_address=ip_addr
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account temporarily locked due to excessive failed login attempts. Try again in 10 minutes."
        )

    # Fetch user
    user = db.query(User).filter(User.email == login_in.email).first()
    if not user or not verify_password(login_in.password, user.hashed_password):
        background_tasks.add_task(
            log_audit_event_task,
            action="LOGIN_FAILED",
            details={"email": login_in.email},
            ip_address=ip_addr
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect email or password"
        )
        
    if not user.is_active:
        background_tasks.add_task(
            log_audit_event_task,
            action="LOGIN_BLOCKED",
            user_id=user.id,
            details={"reason": "frozen"},
            ip_address=ip_addr
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is frozen by administrator. Please contact support."
        )
        
    # Generate tokens
    access_token = create_access_token(subject=user.id)
    refresh_token = create_refresh_token(subject=user.id)
    
    background_tasks.add_task(
        log_audit_event_task,
        action="LOGIN_SUCCESS",
        user_id=user.id,
        details={"email": user.email},
        ip_address=ip_addr
    )
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }

@router.post("/refresh", response_model=Token)
def refresh(
    refresh_token: str,
    db: Session = Depends(get_db)
):
    user_id = verify_token(refresh_token, token_type="refresh")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid refresh token"
        )
        
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
        
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive"
        )
        
    access_token = create_access_token(subject=user.id)
    new_refresh_token = create_refresh_token(subject=user.id)
    
    return {
        "access_token": access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer"
    }

@router.get("/me", response_model=UserOut)
def read_user_me(current_user: User = Depends(get_current_user)):
    return current_user
