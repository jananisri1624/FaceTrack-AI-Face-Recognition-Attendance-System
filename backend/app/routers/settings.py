"""System settings and audit log endpoints."""

from typing import List
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.audit import AuditLog
from app.models.user import User
from app.schemas.analytics import AuditLogOut, SystemSettingsOut, SystemSettingsUpdate
from app.security.auth import get_current_user, require_roles
from app.services.attendance_service import get_or_create_system_settings
from app.services.audit_service import log_audit_event

router = APIRouter(tags=["Settings & Audit Logs"])


@router.get("/settings", response_model=SystemSettingsOut)
def get_settings_endpoint(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return get_or_create_system_settings(db)


@router.put("/settings", response_model=SystemSettingsOut)
def update_settings_endpoint(
    payload: SystemSettingsUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    settings_row = get_or_create_system_settings(db)
    updates = payload.model_dump(exclude_unset=True)
    for k, v in updates.items():
        setattr(settings_row, k, v)
    db.commit()
    db.refresh(settings_row)

    log_audit_event(
        db=db,
        action="SETTINGS_UPDATE",
        entity_type="system_settings",
        entity_id=str(settings_row.id),
        user_id=current_user.id,
        details=updates,
        ip_address=request.client.host if request.client else None,
    )
    return settings_row


@router.get("/audit-logs", response_model=List[AuditLogOut])
def list_audit_logs(
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin")),
):
    rows = (
        db.query(AuditLog, User)
        .outerjoin(User, AuditLog.user_id == User.id)
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        AuditLogOut(
            id=log.id,
            user_id=log.user_id,
            username=u.username if u else None,
            action=log.action,
            entity_type=log.entity_type,
            entity_id=log.entity_id,
            details=log.details,
            ip_address=log.ip_address,
            created_at=log.created_at,
        )
        for log, u in rows
    ]
