from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import List
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.transaction import Transaction
from app.models.audit import AuditLog
from app.core.config import settings

class FraudDetectionService:
    @staticmethod
    def evaluate_transaction(
        db: Session, 
        sender_account_id: str, 
        receiver_account_id: str, 
        amount: Decimal
    ) -> List[str]:
        warnings = []
        
        # 1. Large transaction alert
        if float(amount) >= settings.FRAUD_LARGE_TRANSACTION_THRESHOLD:
            warnings.append(f"Transaction exceeds large transaction limit of ${settings.FRAUD_LARGE_TRANSACTION_THRESHOLD}")
            
        # 2. Duplicate payment detection (same sender, receiver, and amount in duplicate window)
        duplicate_cutoff = datetime.now(timezone.utc) - timedelta(seconds=settings.FRAUD_DUPLICATE_WINDOW_SECONDS)
        
        duplicate_exists = db.query(Transaction).filter(
            Transaction.sender_account_id == sender_account_id,
            Transaction.receiver_account_id == receiver_account_id,
            Transaction.amount == amount,
            Transaction.status == "COMPLETED",
            Transaction.created_at >= duplicate_cutoff
        ).first()
        
        if duplicate_exists:
            warnings.append(f"Duplicate payment detected. A transfer of ${amount} was completed in the last {settings.FRAUD_DUPLICATE_WINDOW_SECONDS // 60} minutes")
            
        # 3. Transaction velocity check
        velocity_cutoff = datetime.now(timezone.utc) - timedelta(seconds=settings.FRAUD_VELOCITY_WINDOW_SECONDS)
        
        recent_txns_count = db.query(Transaction).filter(
            Transaction.sender_account_id == sender_account_id,
            Transaction.created_at >= velocity_cutoff
        ).count()
        
        if recent_txns_count >= settings.FRAUD_VELOCITY_LIMIT:
            warnings.append(f"Excessive transaction velocity: user made {recent_txns_count} transactions in the last {settings.FRAUD_VELOCITY_WINDOW_SECONDS} seconds (limit is {settings.FRAUD_VELOCITY_LIMIT})")
            
        return warnings

    @staticmethod
    def check_brute_force_login(db: Session, email: str) -> bool:
        # Check failed logins in the last 10 minutes
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=10)
        
        failed_logs = db.query(AuditLog).filter(
            AuditLog.action == "LOGIN_FAILED",
            AuditLog.created_at >= cutoff
        ).all()
        
        failed_attempts = 0
        for log in failed_logs:
            if log.details and isinstance(log.details, dict) and log.details.get("email") == email:
                failed_attempts += 1
                
        return failed_attempts >= settings.FRAUD_FAILED_ATTEMPTS_LIMIT
