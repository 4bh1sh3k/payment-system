import os
import logging
from datetime import datetime, timezone
from app.core.database import SessionLocal
from app.models.audit import AuditLog

# Setup directory for local notification logs
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "logs")
os.makedirs(LOG_DIR, exist_ok=True)
NOTIF_LOG_PATH = os.path.join(LOG_DIR, "notifications.log")

# Setup python logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def log_audit_event_task(action: str, user_id: str = None, details: dict = None, ip_address: str = None):
    """Background task to insert audit logs without slowing down the HTTP response thread."""
    db = SessionLocal()
    try:
        audit_log = AuditLog(
            user_id=user_id,
            action=action,
            details=details,
            ip_address=ip_address
        )
        db.add(audit_log)
        db.commit()
    except Exception as e:
        logger.error(f"Failed to log audit event {action}: {str(e)}")
        db.rollback()
    finally:
        db.close()

from app.services.s3 import s3_backup_service

def send_notification_task(email: str, subject: str, body: str):
    """Background task to simulate email notifications by logging them to a local file."""
    timestamp = datetime.now(timezone.utc).isoformat()
    log_entry = (
        f"=======================================================================\n"
        f"TIMESTAMP: {timestamp}\n"
        f"RECIPIENT: {email}\n"
        f"SUBJECT:   {subject}\n"
        f"-----------------------------------------------------------------------\n"
        f"{body}\n"
        f"=======================================================================\n\n"
    )
    try:
        with open(NOTIF_LOG_PATH, "a", encoding="utf-8") as f:
            f.write(log_entry)
        logger.info(f"Notification mock dispatched to {email}: {subject}")
        # Back up the notification log file to AWS S3 bucket
        s3_backup_service.upload_log_file(NOTIF_LOG_PATH, "audit-backups/notifications.log")
    except Exception as e:
        logger.error(f"Failed to write notification mock: {str(e)}")

def process_fraud_alerts_task(email: str, transaction_ref: str, warnings: list):
    """Background task to simulate sending fraud alert messages to security and user."""
    subject = f"🚨 SECURITY ALERT: Suspicious Transaction - {transaction_ref}"
    body = (
        f"Dear User,\n\n"
        f"Our automated fraud detection engine flagged a transaction (Ref: {transaction_ref}) "
        f"associated with your profile due to the following triggers:\n"
        + "".join([f"- {warning}\n" for warning in warnings]) +
        f"\nIf this transaction was not authorized by you, please freeze your account immediately via the user settings portal."
    )
    send_notification_task(email, subject, body)
