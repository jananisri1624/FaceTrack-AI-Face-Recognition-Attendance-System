"""Attendance session and record management with duplicate prevention and audit logging."""

from datetime import date, datetime, timedelta, timezone
from typing import Optional, Tuple
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.attendance import Attendance, AttendanceSession
from app.models.audit import SystemSetting
from app.models.student import Student
from app.services.audit_service import log_audit_event


def get_or_create_system_settings(db: Session) -> SystemSetting:
    settings_row = db.query(SystemSetting).first()
    if not settings_row:
        settings_row = SystemSetting()
        db.add(settings_row)
        db.commit()
        db.refresh(settings_row)
    return settings_row


def get_or_create_active_session(
    db: Session,
    session_id: Optional[int] = None,
    user_id: Optional[int] = None,
) -> AttendanceSession:
    """Return the requested active session, or today's default active session."""
    if session_id is not None:
        session_obj = (
            db.query(AttendanceSession).filter(AttendanceSession.id == session_id).first()
        )
        if session_obj:
            return session_obj

    today = date.today()
    existing = (
        db.query(AttendanceSession)
        .filter(
            AttendanceSession.session_date == today,
            AttendanceSession.status == "active",
        )
        .order_by(AttendanceSession.id.desc())
        .first()
    )
    if existing:
        return existing

    code = f"SES-{today.strftime('%Y%m%d')}-01"
    # Ensure unique code if closed sessions exist today
    count_today = (
        db.query(AttendanceSession)
        .filter(AttendanceSession.session_date == today)
        .count()
    )
    if count_today > 0:
        code = f"SES-{today.strftime('%Y%m%d')}-{count_today + 1:02d}"

    new_session = AttendanceSession(
        session_code=code,
        name=f"Daily Attendance Session ({today.isoformat()})",
        session_date=today,
        status="active",
        created_by=user_id,
    )
    db.add(new_session)
    db.commit()
    db.refresh(new_session)
    return new_session


def record_attendance(
    db: Session,
    student: Student,
    session_obj: AttendanceSession,
    recognition_method: str = "face_auto",
    verification_status: str = "verified",
    confidence_score: Optional[float] = None,
    liveness_challenge: Optional[str] = None,
    liveness_passed: bool = False,
    forced_status: Optional[str] = None,
    notes: Optional[str] = None,
    user_id: Optional[int] = None,
    ip_address: Optional[str] = None,
) -> Tuple[Attendance, bool]:
    """
    Create one attendance record per student per session.
    Returns (attendance_record, created_new_bool).
    If already marked for this session, returns existing record with created_new_bool=False.
    """
    existing = (
        db.query(Attendance)
        .filter(
            Attendance.student_id == student.id,
            Attendance.session_id == session_obj.id,
        )
        .first()
    )
    if existing:
        return existing, False

    sys_settings = get_or_create_system_settings(db)
    now_utc = datetime.now(timezone.utc)
    start_time = session_obj.start_time
    if start_time.tzinfo is None:
        start_time = start_time.replace(tzinfo=timezone.utc)

    computed_status = forced_status
    if computed_status is None:
        late_cutoff = start_time + timedelta(minutes=sys_settings.late_threshold_minutes)
        computed_status = "late" if now_utc > late_cutoff else "present"

    record = Attendance(
        student_id=student.id,
        session_id=session_obj.id,
        date=session_obj.session_date,
        check_in_time=now_utc,
        status=computed_status,
        recognition_method=recognition_method,
        verification_status=verification_status,
        confidence_score=confidence_score,
        liveness_challenge=liveness_challenge,
        liveness_passed=liveness_passed,
        notes=notes,
    )
    db.add(record)
    try:
        db.commit()
        db.refresh(record)
    except IntegrityError:
        db.rollback()
        existing = (
            db.query(Attendance)
            .filter(
                Attendance.student_id == student.id,
                Attendance.session_id == session_obj.id,
            )
            .first()
        )
        return existing, False

    log_audit_event(
        db=db,
        action="ATTENDANCE_MARK",
        entity_type="attendance",
        entity_id=str(record.id),
        user_id=user_id,
        details={
            "student_id": student.student_id,
            "session_id": session_obj.id,
            "status": record.status,
            "method": recognition_method,
            "similarity_score": confidence_score,
        },
        ip_address=ip_address,
    )
    return record, True
