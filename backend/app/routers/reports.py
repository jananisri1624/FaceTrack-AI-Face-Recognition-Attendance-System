"""Report export endpoints (CSV, Excel, PDF)."""

from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.security.auth import get_current_user
from app.services.analytics_service import (
    export_attendance_csv,
    export_attendance_excel,
    export_attendance_pdf,
    query_attendance_dataframe,
)

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/csv")
def download_csv_report(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    department_id: Optional[int] = Query(None),
    student_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    df = query_attendance_dataframe(db, start_date, end_date, department_id, student_id)
    content = export_attendance_csv(df)
    return Response(
        content=content,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=facetrack_attendance_report.csv"},
    )


@router.get("/excel")
def download_excel_report(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    department_id: Optional[int] = Query(None),
    student_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    df = query_attendance_dataframe(db, start_date, end_date, department_id, student_id)
    content = export_attendance_excel(df)
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=facetrack_attendance_report.xlsx"},
    )


@router.get("/pdf")
def download_pdf_report(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    department_id: Optional[int] = Query(None),
    student_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    df = query_attendance_dataframe(db, start_date, end_date, department_id, student_id)
    content = export_attendance_pdf(df)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=facetrack_attendance_report.pdf"},
    )
