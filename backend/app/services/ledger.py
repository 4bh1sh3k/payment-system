from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.account import Account
from app.models.ledger import LedgerEntry
from app.models.transaction import Transaction
from app.schemas.ledger import LedgerIntegrityReport, AccountDriftDetail

class LedgerIntegrityService:
    @staticmethod
    def verify_ledger(db: Session) -> LedgerIntegrityReport:
        drifts = []
        accounts = db.query(Account).all()
        
        # 1. Validate balance consistency per account
        for account in accounts:
            # Query credit sum
            credits = db.query(func.coalesce(func.sum(LedgerEntry.amount), 0))\
                .filter(LedgerEntry.account_id == account.id, LedgerEntry.entry_type == "CREDIT").scalar() or Decimal("0.0")
            
            # Query debit sum
            debits = db.query(func.coalesce(func.sum(LedgerEntry.amount), 0))\
                .filter(LedgerEntry.account_id == account.id, LedgerEntry.entry_type == "DEBIT").scalar() or Decimal("0.0")
            
            computed_balance = Decimal(credits) - Decimal(debits)
            stored_balance = Decimal(account.balance)
            drift = stored_balance - computed_balance
            
            # Allow minor floating point difference, flag if absolute drift > 0.0001
            if abs(drift) > Decimal("0.0001"):
                drifts.append(AccountDriftDetail(
                    account_id=account.id,
                    account_number=account.account_number,
                    stored_balance=stored_balance,
                    computed_balance=computed_balance,
                    drift=drift
                ))
        
        # 2. Check transactional ledger parity (DEBIT total = CREDIT total for internal transfers)
        unbalanced_transactions_count = 0
        completed_transactions = db.query(Transaction).filter(Transaction.status == "COMPLETED").all()
        
        for txn in completed_transactions:
            if txn.sender_account_id and txn.receiver_account_id:
                # Internal transfer: must be balanced
                credits_sum = db.query(func.coalesce(func.sum(LedgerEntry.amount), 0))\
                    .filter(LedgerEntry.transaction_id == txn.id, LedgerEntry.entry_type == "CREDIT").scalar() or Decimal("0.0")
                
                debits_sum = db.query(func.coalesce(func.sum(LedgerEntry.amount), 0))\
                    .filter(LedgerEntry.transaction_id == txn.id, LedgerEntry.entry_type == "DEBIT").scalar() or Decimal("0.0")
                
                if abs(Decimal(credits_sum) - Decimal(debits_sum)) > Decimal("0.0001"):
                    unbalanced_transactions_count += 1
        
        is_healthy = len(drifts) == 0 and unbalanced_transactions_count == 0
        
        return LedgerIntegrityReport(
            is_healthy=is_healthy,
            total_accounts_checked=len(accounts),
            unbalanced_transactions_count=unbalanced_transactions_count,
            drifting_accounts_count=len(drifts),
            drifts=drifts
        )
