"""Attendance records, sessions, manual entry, and authorized correction endpoints."""

from datetime import date, datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.attendance import Attendance, AttendanceSession
from app.models.student import Student
from app.models.user import Department, User
from app.schemas.attendance import (
    AttendanceCorrectionRequest,
    AttendanceMarkRequest,
    AttendanceOut,
    AttendanceSessionCreate,
    AttendanceSessionOut,
)
from app.security.auth import get_current_user, require_roles
from app.services.attendance_service import get_or_create_active_session, record_attendance
from app.services.audit_service import log_audit_event

router = APIRouter(prefix="/attendance", tags=["Attendance"])


def _to_attendance_out(att: Attendance, stu: Student, dept: Department, sess: AttendanceSession) -> AttendanceOut:
    return AttendanceOut(
        id=att.id,
        student_db_id=stu.id,
        student_id=stu.student_id,
        student_name=stu.full_name,
        department_name=dept.name if dept else None,
        session_id=sess.id,
        session_code=sess.session_code,
        session_name=sess.name,
        date=att.date,
        check_in_time=att.check_in_time,
        check_out_time=att.check_out_time,
        status=att.status,
        recognition_method=att.recognition_method,
        verification_status=att.verification_status,
        confidence_score=att.confidence_score,
        liveness_challenge=att.liveness_challenge,
        liveness_passed=att.liveness_passed,
        notes=att.notes,
        created_at=att.created_at,
    )


@router.get("/sessions", response_model=List[AttendanceSessionOut])
def list_sessions(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    rows = (
        db.query(AttendanceSession, Department)
        .outerjoin(Department, AttendanceSession.department_id == Department.id)
        .order_by(AttendanceSession.session_date.desc(), AttendanceSession.id.desc())
        .limit(50)
        .all()
    )
    return [
        AttendanceSessionOut(
            id=s.id,
            session_code=s.session_code,
            name=s.name,
            department_id=s.department_id,
            department_name=d.name if d else None,
            session_date=s.session_date,
            start_time=s.start_time,
            end_time=s.end_time,
            status=s.status,
            created_at=s.created_at,
        )
        for s, d in rows
    ]


@router.post("/sessions", response_model=AttendanceSessionOut, status_code=status.HTTP_201_CREATED)
def create_session(
    payload: AttendanceSessionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "operator")),
):
    target_date = payload.session_date or date.today()
    count_today = (
        db.query(AttendanceSession)
        .filter(AttendanceSession.session_date == target_date)
        .count()
    )
    code = f"SES-{target_date.strftime('%Y%m%d')}-{count_today + 1:02d}"
    sess = AttendanceSession(
        session_code=code,
        name=payload.name,
        department_id=payload.department_id,
        session_date=target_date,
        status="active",
        created_by=current_user.id,
    )
    db.add(sess)
    db.commit()
    db.refresh(sess)
    dept = db.query(Department).filter(Department.id == sess.department_id).first() if sess.department_id else None
    return AttendanceSessionOut(
        id=sess.id,
        session_code=sess.session_code,
        name=sess.name,
        department_id=sess.department_id,
        department_name=dept.name if dept else None,
        session_date=sess.session_date,
        start_time=sess.start_time,
        end_time=sess.end_time,
        status=sess.status,
        created_at=sess.created_at,
    )


@router.get("", response_model=List[AttendanceOut])
def list_attendance(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    department_id: Optional[int] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = (
        db.query(Attendance, Student, Department, AttendanceSession)
        .join(Student, Attendance.student_id == Student.id)
        .join(Department, Student.department_id == Department.id)
        .join(AttendanceSession, Attendance.session_id == AttendanceSession.id)
    )
    if start_date:
        q = q.filter(Attendance.date >= start_date)
    if end_date:
        q = q.filter(Attendance.date <= end_date)
    if department_id is not None:
        q = q.filter(Student.department_id == department_id)
    if status_filter:
        q = q.filter(Attendance.status == status_filter)
    if search:
        pattern = f"%{search.strip()}%"
        q = q.filter(
            (Student.student_id.ilike(pattern)) | (Student.full_name.ilike(pattern))
        )

    rows = q.order_by(Attendance.date.desc(), Attendance.check_in_time.desc()).limit(500).all()
    return [_to_attendance_out(att, stu, dept, sess) for att, stu, dept, sess in rows]


@router.post("/mark", response_model=AttendanceOut, status_code=status.HTTP_201_CREATED)
def mark_attendance_manual(
    payload: AttendanceMarkRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "operator")),
):
    student = db.query(Student).filter(Student.student_id == payload.student_id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    session_obj = get_or_create_active_session(
        db=db, session_id=payload.session_id, user_id=current_user.id
    )
    record, created = record_attendance(
        db=db,
        student=student,
        session_obj=session_obj,
        recognition_method="manual",
        verification_status="manual_override",
        forced_status=payload.status,
        notes=payload.notes,
        user_id=current_user.id,
        ip_address=request.client.host if request.client else None,
    )
    if not created:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Attendance already marked for {student.student_id} in session {session_obj.session_code}.",
        )

    dept = db.query(Department).filter(Department.id == student.department_id).first()
    return _to_attendance_out(record, student, dept, session_obj)


@router.put("/{attendance_id}", response_model=AttendanceOut)
def correct_attendance(
    attendance_id: int,
    payload: AttendanceCorrectionRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    record = db.query(Attendance).filter(Attendance.id == attendance_id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attendance record not found")

    old_status = record.status
    record.status = payload.status
    record.verification_status = "admin_corrected"
    if payload.check_out_time is not None:
        record.check_out_time = payload.check_out_time
    record.notes = f"[Admin Correction by {current_user.username}]: {payload.reason}"
    record.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(record)

    log_audit_event(
        db=db,
        action="ATTENDANCE_CORRECT",
        entity_type="attendance",
        entity_id=str(record.id),
        user_id=current_user.id,
        details={
            "old_status": old_status,
            "new_status": payload.status,
            "reason": payload.reason,
        },
        ip_address=request.client.host if request.client else None,
    )

    stu = db.query(Student).filter(Student.id == record.student_id).first()
    dept = db.query(Department).filter(Department.id == stu.department_id).first()
    sess = db.query(AttendanceSession).filter(AttendanceSession.id == record.session_id).first()
    return _to_attendance_out(record, stu, dept, sess)


@router.get("/student/{student_id}", response_model=List[AttendanceOut])
def get_student_attendance(
    student_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    student = db.query(Student).filter(Student.student_id == student_id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    rows = (
        db.query(Attendance, Student, Department, AttendanceSession)
        .join(Student, Attendance.student_id == Student.id)
        .join(Department, Student.department_id == Department.id)
        .join(AttendanceSession, Attendance.session_id == AttendanceSession.id)
        .filter(Student.id == student.id)
        .order_by(Attendance.date.desc(), Attendance.check_in_time.desc())
        .all()
    )
    return [_to_attendance_out(att, stu, dept, sess) for att, stu, dept, sess in rows]


@router.get("/summary")
def get_attendance_summary(
    target_date: Optional[date] = Query(None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    d = target_date or date.today()
    total_students = db.query(Student).filter(Student.is_active.is_(True)).count()
    records = db.query(Attendance).filter(Attendance.date == d).all()
    present = sum(1 for r in records if r.status == "present")
    late = sum(1 for r in records if r.status == "late")
    absent = max(0, total_students - (present + late))
    rate = round(((present + late) / total_students) * 100.0, 1) if total_students > 0 else 0.0
    return {
        "date": d.isoformat(),
        "total_students": total_students,
        "present": present,
        "late": late,
        "absent": absent,
        "attendance_percentage": rate,
    }
