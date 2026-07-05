from datetime import datetime
from decimal import Decimal
from typing import List, Dict, Any
from pydantic import BaseModel, ConfigDict

class LedgerEntryOut(BaseModel):
    id: str
    transaction_id: str
    account_id: str
    entry_type: str  # "DEBIT" or "CREDIT"
    amount: Decimal
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class AccountDriftDetail(BaseModel):
    account_id: str
    account_number: str
    stored_balance: Decimal
    computed_balance: Decimal
    drift: Decimal

class LedgerIntegrityReport(BaseModel):
    is_healthy: bool
    total_accounts_checked: int
    unbalanced_transactions_count: int
    drifting_accounts_count: int
    drifts: List[AccountDriftDetail]
