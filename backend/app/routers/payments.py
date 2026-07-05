import uuid
import random
import string
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, status, Request, BackgroundTasks
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.user import User
from app.models.account import Account
from app.models.transaction import Transaction
from app.models.ledger import LedgerEntry
from app.schemas.transaction import TransferRequest, ExternalFundingRequest, TransactionOut
from app.routers.deps import get_current_user
from app.services.fraud import FraudDetectionService
from app.tasks.tasks import log_audit_event_task, send_notification_task, process_fraud_alerts_task
from app.services.cache import cache_service

router = APIRouter(prefix="/payments", tags=["Payments"])

def generate_txn_reference(prefix: str = "TXN") -> str:
    return f"{prefix}-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=10))

@router.post("/transfer", response_model=TransactionOut)
def initiate_transfer(
    transfer_in: TransferRequest,
    background_tasks: BackgroundTasks,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    ip_addr = request.client.host if request.client else "unknown"
    
    # 1. Fetch sender's default account
    sender_account = db.query(Account).filter(Account.user_id == current_user.id).first()
    if not sender_account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sender account not found"
        )
        
    # 2. Fetch receiver account
    receiver_account = db.query(Account).filter(Account.account_number == transfer_in.receiver_account_number).first()
    if not receiver_account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Destination account not found"
        )
        
    if sender_account.id == receiver_account.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot transfer funds to the same account"
        )
        
    amount = Decimal(str(transfer_in.amount))
    
    # 3. Check for sufficient funds
    if sender_account.balance < amount:
        background_tasks.add_task(
            log_audit_event_task,
            action="TRANSFER_FAILED_INSUFFICIENT_FUNDS",
            user_id=current_user.id,
            details={"sender_account": sender_account.account_number, "receiver_account": receiver_account.account_number, "amount": float(amount)},
            ip_address=ip_addr
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Insufficient funds to complete this transfer"
        )
        
    # 4. Run Fraud rules
    fraud_warnings = FraudDetectionService.evaluate_transaction(
        db, sender_account.id, receiver_account.id, amount
    )
    
    txn_ref = generate_txn_reference("TXN")
    
    # Check if there are blocking fraud warnings (duplicate or velocity limits)
    blocking_warnings = [w for w in fraud_warnings if "Duplicate" in w or "velocity" in w]
    if blocking_warnings:
        # Create rejected transaction record
        failed_txn = Transaction(
            sender_account_id=sender_account.id,
            receiver_account_id=receiver_account.id,
            amount=amount,
            currency="USD",
            status="REJECTED",
            reference=txn_ref,
            description=f"REJECTED: {blocking_warnings[0]}"
        )
        db.add(failed_txn)
        db.commit()
        
        background_tasks.add_task(
            log_audit_event_task,
            action="TRANSFER_BLOCKED_FRAUD",
            user_id=current_user.id,
            details={"reference": txn_ref, "warnings": blocking_warnings},
            ip_address=ip_addr
        )
        
        background_tasks.add_task(
            process_fraud_alerts_task,
            email=current_user.email,
            transaction_ref=txn_ref,
            warnings=blocking_warnings
        )
        
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=blocking_warnings[0]
        )
        
    # 5. Process standard transaction (with double-entry ledger entries in single DB transaction)
    try:
        # Deduct sender balance
        sender_account.balance -= amount
        # Add receiver balance
        receiver_account.balance += amount
        
        # Create transaction record
        transaction = Transaction(
            sender_account_id=sender_account.id,
            receiver_account_id=receiver_account.id,
            amount=amount,
            currency="USD",
            status="COMPLETED",
            reference=txn_ref,
            description=transfer_in.description or "Internal Fund Transfer"
        )
        db.add(transaction)
        db.flush()  # Retrieve transaction ID
        
        # Double-entry ledger entries
        debit_entry = LedgerEntry(
            transaction_id=transaction.id,
            account_id=sender_account.id,
            entry_type="DEBIT",
            amount=amount
        )
        credit_entry = LedgerEntry(
            transaction_id=transaction.id,
            account_id=receiver_account.id,
            entry_type="CREDIT",
            amount=amount
        )
        db.add(debit_entry)
        db.add(credit_entry)
        
        # Commit the transaction block
        db.commit()
        db.refresh(transaction)
        
        # Invalidate stats cache for sender and receiver
        cache_service.delete(f"dashboard_stats:{current_user.role}:{current_user.id}")
        receiver_user_id = receiver_account.user_id
        receiver_user = db.query(User).filter(User.id == receiver_user_id).first()
        if receiver_user:
            cache_service.delete(f"dashboard_stats:{receiver_user.role}:{receiver_user_id}")
    except Exception as e:
        db.rollback()
        background_tasks.add_task(
            log_audit_event_task,
            action="TRANSFER_FAILED_DATABASE_ERROR",
            user_id=current_user.id,
            details={"message": str(e)},
            ip_address=ip_addr
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database transaction error during transfer processing"
        )
        
    # 6. Post-transaction operations
    # If there was a high-amount warning (non-blocking but suspicious)
    if fraud_warnings:
        background_tasks.add_task(
            log_audit_event_task,
            action="TRANSFER_SUSPICIOUS",
            user_id=current_user.id,
            details={"reference": txn_ref, "warnings": fraud_warnings},
            ip_address=ip_addr
        )
        background_tasks.add_task(
            process_fraud_alerts_task,
            email=current_user.email,
            transaction_ref=txn_ref,
            warnings=fraud_warnings
        )
    else:
        background_tasks.add_task(
            log_audit_event_task,
            action="TRANSFER_COMPLETED",
            user_id=current_user.id,
            details={"reference": txn_ref, "sender": sender_account.account_number, "receiver": receiver_account.account_number, "amount": float(amount)},
            ip_address=ip_addr
        )
        
    # Send mock notifications to both users
    background_tasks.add_task(
        send_notification_task,
        email=current_user.email,
        subject=f"Debit Alert: USD {amount} Transferred",
        body=f"Your account {sender_account.account_number} was debited USD {amount} (Ref: {txn_ref}) sent to {receiver_account.account_number}."
    )
    
    receiver_user = db.query(User).filter(User.id == receiver_account.user_id).first()
    if receiver_user:
        background_tasks.add_task(
            send_notification_task,
            email=receiver_user.email,
            subject=f"Credit Alert: USD {amount} Received",
            body=f"Your account {receiver_account.account_number} was credited USD {amount} (Ref: {txn_ref}) received from {sender_account.account_number}."
        )
        
    return transaction

@router.post("/deposit", response_model=TransactionOut)
def deposit_mock(
    funding_in: ExternalFundingRequest,
    background_tasks: BackgroundTasks,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    ip_addr = request.client.host if request.client else "unknown"
    account = db.query(Account).filter(Account.user_id == current_user.id).first()
    if not account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found"
        )
        
    amount = Decimal(str(funding_in.amount))
    txn_ref = generate_txn_reference("DEP")
    
    try:
        account.balance += amount
        transaction = Transaction(
            sender_account_id=None,  # Null represents external funding source
            receiver_account_id=account.id,
            amount=amount,
            currency="USD",
            status="COMPLETED",
            reference=txn_ref,
            description=funding_in.description or "Mock Wire Deposit"
        )
        db.add(transaction)
        db.flush()
        
        credit_entry = LedgerEntry(
            transaction_id=transaction.id,
            account_id=account.id,
            entry_type="CREDIT",
            amount=amount
        )
        db.add(credit_entry)
        db.commit()
        db.refresh(transaction)
        
        # Invalidate stats cache
        cache_service.delete(f"dashboard_stats:{current_user.role}:{current_user.id}")
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process deposit: {str(e)}"
        )
        
    background_tasks.add_task(
        log_audit_event_task,
        action="DEPOSIT_COMPLETED",
        user_id=current_user.id,
        details={"reference": txn_ref, "account": account.account_number, "amount": float(amount)},
        ip_address=ip_addr
    )
    
    background_tasks.add_task(
        send_notification_task,
        email=current_user.email,
        subject=f"Credit Alert: USD {amount} Deposited",
        body=f"Your account {account.account_number} was credited USD {amount} via external mock deposit (Ref: {txn_ref})."
    )
    
    return transaction

@router.post("/withdraw", response_model=TransactionOut)
def withdraw_mock(
    funding_in: ExternalFundingRequest,
    background_tasks: BackgroundTasks,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    ip_addr = request.client.host if request.client else "unknown"
    account = db.query(Account).filter(Account.user_id == current_user.id).first()
    if not account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found"
        )
        
    amount = Decimal(str(funding_in.amount))
    
    if account.balance < amount:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Insufficient funds for withdrawal"
        )
        
    txn_ref = generate_txn_reference("WDW")
    
    try:
        account.balance -= amount
        transaction = Transaction(
            sender_account_id=account.id,
            receiver_account_id=None,  # Null represents external payout destination
            amount=amount,
            currency="USD",
            status="COMPLETED",
            reference=txn_ref,
            description=funding_in.description or "Mock ACH Withdrawal"
        )
        db.add(transaction)
        db.flush()
        
        debit_entry = LedgerEntry(
            transaction_id=transaction.id,
            account_id=account.id,
            entry_type="DEBIT",
            amount=amount
        )
        db.add(debit_entry)
        db.commit()
        db.refresh(transaction)
        
        # Invalidate stats cache
        cache_service.delete(f"dashboard_stats:{current_user.role}:{current_user.id}")
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process withdrawal: {str(e)}"
        )
        
    background_tasks.add_task(
        log_audit_event_task,
        action="WITHDRAWAL_COMPLETED",
        user_id=current_user.id,
        details={"reference": txn_ref, "account": account.account_number, "amount": float(amount)},
        ip_address=ip_addr
    )
    
    background_tasks.add_task(
        send_notification_task,
        email=current_user.email,
        subject=f"Debit Alert: USD {amount} Withdrawn",
        body=f"Your account {account.account_number} was debited USD {amount} via external mock withdrawal (Ref: {txn_ref})."
    )
    
    return transaction
