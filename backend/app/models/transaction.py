import uuid
from sqlalchemy import Column, String, Numeric, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.core.database import Base

class Transaction(Base):
    __tablename__ = "transactions"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    sender_account_id = Column(String(36), ForeignKey("accounts.id", ondelete="SET NULL"), nullable=True, index=True)
    receiver_account_id = Column(String(36), ForeignKey("accounts.id", ondelete="SET NULL"), nullable=True, index=True)
    amount = Column(Numeric(15, 4), nullable=False)
    currency = Column(String(3), default="USD", nullable=False)
    status = Column(String(50), default="PENDING", nullable=False)  # "PENDING", "COMPLETED", "FAILED", "REJECTED"
    reference = Column(String(100), unique=True, index=True, nullable=False)
    description = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    
    # Relationships
    ledger_entries = relationship("LedgerEntry", back_populates="transaction", cascade="all, delete-orphan")
