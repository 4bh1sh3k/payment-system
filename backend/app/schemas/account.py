from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict

class AccountBase(BaseModel):
    currency: str = "USD"

class AccountCreate(AccountBase):
    user_id: str

class AccountOut(AccountBase):
    id: str
    user_id: str
    account_number: str
    balance: Decimal
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
