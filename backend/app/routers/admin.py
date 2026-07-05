from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks, Request
from sqlalchemy.orm import Session
from sqlalchemy import or_, desc
from app.core.database import get_db
from app.models.user import User
from app.models.account import Account
from app.models.audit import AuditLog
from app.schemas.user import UserOut, UserUpdate
from app.schemas.audit import AuditLogOut
from app.schemas.ledger import LedgerIntegrityReport
from app.routers.deps import get_current_admin
from app.services.ledger import LedgerIntegrityService
from app.tasks.tasks import log_audit_event_task

router = APIRouter(prefix="/admin", dependencies=[Depends(get_current_admin)], tags=["Admin Controls"])

@router.get("/users", response_model=List[UserOut])
def get_users_list(
    db: Session = Depends(get_db),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    search: Optional[str] = None
):
    query = db.query(User)
    if search:
        query = query.filter(
            or_(
                User.email.ilike(f"%{search}%"),
                User.full_name.ilike(f"%{search}%")
            )
        )
    users = query.offset(offset).limit(limit).all()
    return users

@router.put("/users/{user_id}/status")
def toggle_user_active_status(
    user_id: str,
    active: bool,
    background_tasks: BackgroundTasks,
    request: Request,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin)
):
    ip_addr = request.client.host if request.client else "unknown"
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
        
    if user.id == current_admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot freeze or modify active state of your own administrative profile"
        )
        
    user.is_active = active
    db.commit()
    
    action_type = "ACCOUNT_ACTIVATED" if active else "ACCOUNT_FROZEN"
    background_tasks.add_task(
        log_audit_event_task,
        action=action_type,
        user_id=user.id,
        details={"admin_email": current_admin.email},
        ip_address=ip_addr
    )
    
    return {"message": f"Successfully updated user active status to {active}", "user_id": user_id, "is_active": active}

@router.get("/audit-logs", response_model=List[AuditLogOut])
def get_system_audit_logs(
    db: Session = Depends(get_db),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    action: Optional[str] = None
):
    query = db.query(AuditLog)
    if action:
        query = query.filter(AuditLog.action == action)
        
    logs = query.order_by(desc(AuditLog.created_at)).offset(offset).limit(limit).all()
    return logs

@router.get("/ledger-check", response_model=LedgerIntegrityReport)
def perform_ledger_integrity_check(
    db: Session = Depends(get_db)
):
    report = LedgerIntegrityService.verify_ledger(db)
    return report
