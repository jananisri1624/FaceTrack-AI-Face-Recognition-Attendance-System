"""Student and Department CRUD endpoints."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.attendance import Attendance
from app.models.student import ConsentRecord, FaceEmbedding, Student
from app.models.user import Department, User
from app.schemas.student import (
    ConsentOut,
    DepartmentCreate,
    DepartmentOut,
    StudentCreate,
    StudentDetailOut,
    StudentOut,
    StudentUpdate,
)
from app.security.auth import get_current_user, require_roles
from app.services.audit_service import log_audit_event

router = APIRouter(tags=["Students & Departments"])


def _build_student_out(db: Session, stu: Student) -> StudentOut:
    dept = db.query(Department).filter(Department.id == stu.department_id).first()
    emb_count = db.query(FaceEmbedding).filter(FaceEmbedding.student_id == stu.id).count()
    total_att = db.query(Attendance).filter(Attendance.student_id == stu.id).count()
    present_att = (
        db.query(Attendance)
        .filter(Attendance.student_id == stu.id, Attendance.status.in_(["present", "late"]))
        .count()
    )
    pct = round((present_att / total_att) * 100.0, 1) if total_att > 0 else 0.0
    return StudentOut(
        id=stu.id,
        student_id=stu.student_id,
        full_name=stu.full_name,
        email=stu.email,
        department_id=stu.department_id,
        department_name=dept.name if dept else None,
        department_code=dept.code if dept else None,
        course=stu.course,
        year=stu.year,
        phone=stu.phone,
        is_active=stu.is_active,
        biometric_enrolled=stu.biometric_enrolled,
        attendance_percentage=pct,
        embedding_count=emb_count,
        created_at=stu.created_at,
        updated_at=stu.updated_at,
    )


@router.get("/departments", response_model=List[DepartmentOut])
def list_departments(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return db.query(Department).order_by(Department.name.asc()).all()


@router.post("/departments", response_model=DepartmentOut, status_code=status.HTTP_201_CREATED)
def create_department(
    payload: DepartmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    existing = (
        db.query(Department)
        .filter((Department.name == payload.name) | (Department.code == payload.code))
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Department name or code already exists",
        )
    dept = Department(**payload.model_dump())
    db.add(dept)
    db.commit()
    db.refresh(dept)
    log_audit_event(
        db=db,
        action="DEPARTMENT_CREATE",
        entity_type="department",
        entity_id=str(dept.id),
        user_id=current_user.id,
        details={"name": dept.name, "code": dept.code},
    )
    return dept


@router.get("/students", response_model=List[StudentOut])
def list_students(
    search: Optional[str] = Query(None),
    department_id: Optional[int] = Query(None),
    enrolled_only: Optional[bool] = Query(None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = db.query(Student)
    if search:
        pattern = f"%{search.strip()}%"
        q = q.filter(
            (Student.student_id.ilike(pattern))
            | (Student.full_name.ilike(pattern))
            | (Student.email.ilike(pattern))
        )
    if department_id is not None:
        q = q.filter(Student.department_id == department_id)
    if enrolled_only is True:
        q = q.filter(Student.biometric_enrolled.is_(True))
    elif enrolled_only is False:
        q = q.filter(Student.biometric_enrolled.is_(False))

    students = q.order_by(Student.created_at.desc()).all()
    if not students:
        return []

    student_ids = [s.id for s in students]
    dept_map = {d.id: d for d in db.query(Department).all()}

    emb_counts = dict(
        db.query(FaceEmbedding.student_id, func.count(FaceEmbedding.id))
        .filter(FaceEmbedding.student_id.in_(student_ids))
        .group_by(FaceEmbedding.student_id)
        .all()
    )

    att_stats = {
        row[0]: (row[1], row[2] or 0)
        for row in db.query(
            Attendance.student_id,
            func.count(Attendance.id),
            func.sum(case((Attendance.status.in_(["present", "late"]), 1), else_=0)),
        )
        .filter(Attendance.student_id.in_(student_ids))
        .group_by(Attendance.student_id)
        .all()
    }

    result: List[StudentOut] = []
    for stu in students:
        dept = dept_map.get(stu.department_id)
        total_att, present_att = att_stats.get(stu.id, (0, 0))
        pct = round((present_att / total_att) * 100.0, 1) if total_att > 0 else 0.0
        result.append(
            StudentOut(
                id=stu.id,
                student_id=stu.student_id,
                full_name=stu.full_name,
                email=stu.email,
                department_id=stu.department_id,
                department_name=dept.name if dept else None,
                department_code=dept.code if dept else None,
                course=stu.course,
                year=stu.year,
                phone=stu.phone,
                is_active=stu.is_active,
                biometric_enrolled=stu.biometric_enrolled,
                attendance_percentage=pct,
                embedding_count=emb_counts.get(stu.id, 0),
                created_at=stu.created_at,
                updated_at=stu.updated_at,
            )
        )
    return result


@router.post("/students", response_model=StudentOut, status_code=status.HTTP_201_CREATED)
def create_student(
    payload: StudentCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "operator")),
):
    if db.query(Student).filter(Student.student_id == payload.student_id).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Student ID '{payload.student_id}' is already registered.",
        )
    if db.query(Student).filter(Student.email == payload.email).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Email '{payload.email}' is already registered.",
        )
    dept = db.query(Department).filter(Department.id == payload.department_id).first()
    if not dept:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Department not found.",
        )

    student = Student(**payload.model_dump())
    db.add(student)
    db.commit()
    db.refresh(student)

    log_audit_event(
        db=db,
        action="STUDENT_CREATE",
        entity_type="student",
        entity_id=str(student.id),
        user_id=current_user.id,
        details={"student_id": student.student_id, "full_name": student.full_name},
        ip_address=request.client.host if request.client else None,
    )
    return _build_student_out(db, student)


@router.get("/students/{student_pk}", response_model=StudentDetailOut)
def get_student(
    student_pk: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    student = db.query(Student).filter(Student.id == student_pk).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    base = _build_student_out(db, student)
    latest_consent = (
        db.query(ConsentRecord)
        .filter(ConsentRecord.student_id == student.id)
        .order_by(ConsentRecord.consented_at.desc())
        .first()
    )
    total_att = db.query(Attendance).filter(Attendance.student_id == student.id).count()
    present_days = (
        db.query(Attendance)
        .filter(Attendance.student_id == student.id, Attendance.status == "present")
        .count()
    )
    late_days = (
        db.query(Attendance)
        .filter(Attendance.student_id == student.id, Attendance.status == "late")
        .count()
    )
    return StudentDetailOut(
        **base.model_dump(),
        latest_consent=ConsentOut.model_validate(latest_consent) if latest_consent else None,
        total_attendance_days=total_att,
        present_days=present_days,
        late_days=late_days,
    )


@router.put("/students/{student_pk}", response_model=StudentOut)
def update_student(
    student_pk: int,
    payload: StudentUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "operator")),
):
    student = db.query(Student).filter(Student.id == student_pk).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    update_data = payload.model_dump(exclude_unset=True)
    if "email" in update_data:
        dup = (
            db.query(Student)
            .filter(Student.email == update_data["email"], Student.id != student_pk)
            .first()
        )
        if dup:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Another student already uses this email address.",
            )
    if "department_id" in update_data:
        if not db.query(Department).filter(Department.id == update_data["department_id"]).first():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")

    for k, v in update_data.items():
        setattr(student, k, v)
    db.commit()
    db.refresh(student)

    log_audit_event(
        db=db,
        action="STUDENT_UPDATE",
        entity_type="student",
        entity_id=str(student.id),
        user_id=current_user.id,
        details=update_data,
        ip_address=request.client.host if request.client else None,
    )
    return _build_student_out(db, student)


@router.delete("/students/{student_pk}", status_code=status.HTTP_200_OK)
def delete_student(
    student_pk: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    student = db.query(Student).filter(Student.id == student_pk).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    sid = student.student_id
    db.delete(student)
    db.commit()

    log_audit_event(
        db=db,
        action="STUDENT_DELETE",
        entity_type="student",
        entity_id=str(student_pk),
        user_id=current_user.id,
        details={"student_id": sid},
        ip_address=request.client.host if request.client else None,
    )
    return {"message": f"Student {sid} and all associated biometric/attendance records deleted."}
