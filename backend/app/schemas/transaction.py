from datetime import datetime
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field

class TransferRequest(BaseModel):
    receiver_account_number: str = Field(..., description="Destination account number")
    amount: Decimal = Field(..., gt=0, description="Amount to transfer")
    description: Optional[str] = Field(None, max_length=255)

class ExternalFundingRequest(BaseModel):
    amount: Decimal = Field(..., gt=0, description="Amount to deposit or withdraw")
    description: Optional[str] = Field(None, max_length=255)

class TransactionOut(BaseModel):
    id: str
    sender_account_id: Optional[str]
    receiver_account_id: Optional[str]
    amount: Decimal
    currency: str
    status: str
    reference: str
    description: Optional[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
