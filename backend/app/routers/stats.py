from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.core.database import get_db
from app.models.user import User
from app.models.account import Account
from app.models.transaction import Transaction
from app.models.audit import AuditLog
from app.routers.deps import get_current_user
from app.services.cache import cache_service
from app.services.ledger import LedgerIntegrityService

router = APIRouter(prefix="/stats", tags=["Dashboard Statistics"])

@router.get("/dashboard")
def get_dashboard_statistics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Differentiate caching key based on user role and user ID
    cache_key = f"dashboard_stats:{current_user.role}:{current_user.id}"
    cached_stats = cache_service.get(cache_key)
    if cached_stats:
        return cached_stats

    # Calculate statistics based on role
    if current_user.role == "admin":
        # System-Wide Admin Statistics
        total_users = db.query(User).count()
        frozen_users = db.query(User).filter(User.is_active == False).count()
        total_accounts = db.query(Account).count()
        
        # Global transaction volumes
        global_volume = db.query(func.coalesce(func.sum(Transaction.amount), 0))\
            .filter(Transaction.status == "COMPLETED").scalar()
            
        completed_txns = db.query(Transaction).filter(Transaction.status == "COMPLETED").count()
        rejected_txns = db.query(Transaction).filter(Transaction.status == "REJECTED").count()
        failed_txns = db.query(Transaction).filter(Transaction.status == "FAILED").count()
        
        # Fast ledger verify summary
        ledger_report = LedgerIntegrityService.verify_ledger(db)
        
        # Recent audit logs
        recent_audits = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(5).all()
        audits_out = [
            {
                "action": log.action,
                "created_at": log.created_at.isoformat(),
                "ip_address": log.ip_address
            }
            for log in recent_audits
        ]

        stats_data = {
            "role": "admin",
            "metrics": {
                "total_users": total_users,
                "frozen_users": frozen_users,
                "total_accounts": total_accounts,
                "total_completed_count": completed_txns,
                "total_rejected_count": rejected_txns,
                "total_failed_count": failed_txns,
                "total_transaction_volume": float(global_volume),
                "ledger_status": "HEALTHY" if ledger_report.is_healthy else "WARNING_DRIFT",
                "drifting_accounts_count": ledger_report.drifting_accounts_count
            },
            "recent_audits": audits_out
        }
    else:
        # Personal User Statistics
        user_accounts = db.query(Account).filter(Account.user_id == current_user.id).all()
        user_account_ids = [acc.id for acc in user_accounts]
        
        if not user_account_ids:
            return {"role": "user", "metrics": {"balance": 0.0, "total_sent": 0.0, "total_received": 0.0}}
            
        # Sum of current balances
        total_balance = sum([acc.balance for acc in user_accounts])
        
        # Sum of sent transfers
        total_sent = db.query(func.coalesce(func.sum(Transaction.amount), 0))\
            .filter(
                Transaction.sender_account_id.in_(user_account_ids),
                Transaction.status == "COMPLETED"
            ).scalar()
            
        # Sum of received transfers
        total_received = db.query(func.coalesce(func.sum(Transaction.amount), 0))\
            .filter(
                Transaction.receiver_account_id.in_(user_account_ids),
                Transaction.status == "COMPLETED"
            ).scalar()

        # Count completed transactions
        tx_count = db.query(Transaction).filter(
            Transaction.status == "COMPLETED",
            (Transaction.sender_account_id.in_(user_account_ids) | Transaction.receiver_account_id.in_(user_account_ids))
        ).count()

        stats_data = {
            "role": "user",
            "account_details": [
                {"account_number": acc.account_number, "balance": float(acc.balance), "currency": acc.currency}
                for acc in user_accounts
            ],
            "metrics": {
                "total_balance": float(total_balance),
                "total_sent_volume": float(total_sent),
                "total_received_volume": float(total_received),
                "total_transactions_count": tx_count
            }
        }

    # Cache the computed stats for 60 seconds
    cache_service.set(cache_key, stats_data, expire_seconds=60)
    return stats_data
