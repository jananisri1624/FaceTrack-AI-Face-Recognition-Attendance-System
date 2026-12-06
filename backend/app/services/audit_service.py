"""Audit logging service for security and compliance tracking."""

import json
from typing import Any, Optional
from sqlalchemy.orm import Session
from app.models.audit import AuditLog


def log_audit_event(
    db: Session,
    action: str,
    entity_type: str,
    entity_id: Optional[str] = None,
    user_id: Optional[int] = None,
    details: Optional[dict[str, Any] | str] = None,
    ip_address: Optional[str] = None,
) -> AuditLog:
    """Persist an immutable audit log entry."""
    serialized_details = None
    if isinstance(details, dict):
        serialized_details = json.dumps(details, default=str)
    elif details is not None:
        serialized_details = str(details)

    entry = AuditLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        details=serialized_details,
        ip_address=ip_address,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry
