"""Analytics computation and CSV/Excel/PDF report export service."""

import csv
import io
from datetime import date, timedelta
from typing import Any, Dict, List, Optional
import openpyxl
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.attendance import Attendance, AttendanceSession
from app.models.student import FaceEmbedding, Student
from app.models.user import Department
from app.schemas.analytics import (
    AlertItem,
    DashboardStatsOut,
    DepartmentAttendancePoint,
    MonthlyTrendPoint,
    RecentActivityItem,
    RecentStudentItem,
    WeeklyTrendPoint,
)


def get_weekly_trends(db: Session, days: int = 7) -> List[WeeklyTrendPoint]:
    today = date.today()
    total_active = db.query(Student).filter(Student.is_active.is_(True)).count()
    points: List[WeeklyTrendPoint] = []

    for i in range(days - 1, -1, -1):
        d = today - timedelta(days=i)
        day_records = db.query(Attendance).filter(Attendance.date == d).all()
        present = sum(1 for r in day_records if r.status == "present")
        late = sum(1 for r in day_records if r.status == "late")
        explicit_absent = sum(1 for r in day_records if r.status == "absent")
        attended = present + late
        absent = max(explicit_absent, total_active - attended) if total_active > 0 else 0
        rate = round((attended / total_active) * 100.0, 1) if total_active > 0 else 0.0
        points.append(
            WeeklyTrendPoint(
                day=d.strftime("%a"),
                date=d.isoformat(),
                present=present,
                late=late,
                absent=absent,
                attendance_rate=rate,
            )
        )
    return points


def get_monthly_trends(db: Session, weeks: int = 6) -> List[MonthlyTrendPoint]:
    today = date.today()
    total_active = db.query(Student).filter(Student.is_active.is_(True)).count()
    points: List[MonthlyTrendPoint] = []

    for w in range(weeks - 1, -1, -1):
        end_d = today - timedelta(days=w * 7)
        start_d = end_d - timedelta(days=6)
        records = (
            db.query(Attendance)
            .filter(Attendance.date >= start_d, Attendance.date <= end_d)
            .all()
        )
        present = sum(1 for r in records if r.status == "present")
        late = sum(1 for r in records if r.status == "late")
        absent = sum(1 for r in records if r.status == "absent")
        denom = max(1, present + late + absent)
        if total_active > 0 and (present + late + absent) == 0:
            rate = 0.0
        else:
            rate = round(((present + late) / denom) * 100.0, 1)
        points.append(
            MonthlyTrendPoint(
                label=f"{start_d.strftime('%b %d')}",
                present=present,
                late=late,
                absent=absent,
                attendance_rate=rate,
            )
        )
    return points


def get_department_attendance(
    db: Session, target_date: Optional[date] = None
) -> List[DepartmentAttendancePoint]:
    d = target_date or date.today()
    departments = db.query(Department).order_by(Department.name.asc()).all()
    result: List[DepartmentAttendancePoint] = []

    for dept in departments:
        total_students = (
            db.query(Student)
            .filter(Student.department_id == dept.id, Student.is_active.is_(True))
            .count()
        )
        present_today = (
            db.query(Attendance)
            .join(Student, Attendance.student_id == Student.id)
            .filter(
                Student.department_id == dept.id,
                Attendance.date == d,
                Attendance.status.in_(["present", "late"]),
            )
            .count()
        )
        rate = round((present_today / total_students) * 100.0, 1) if total_students > 0 else 0.0
        result.append(
            DepartmentAttendancePoint(
                department_id=dept.id,
                department_name=dept.name,
                department_code=dept.code,
                total_students=total_students,
                present_today=present_today,
                attendance_rate=rate,
            )
        )
    return result


def get_dashboard_stats(db: Session) -> DashboardStatsOut:
    today = date.today()
    total_students = db.query(Student).filter(Student.is_active.is_(True)).count()
    enrolled_students = (
        db.query(Student)
        .filter(Student.is_active.is_(True), Student.biometric_enrolled.is_(True))
        .count()
    )

    today_records = db.query(Attendance).filter(Attendance.date == today).all()
    present_today = sum(1 for r in today_records if r.status == "present")
    late_today = sum(1 for r in today_records if r.status == "late")
    attended_today = present_today + late_today
    absent_today = max(0, total_students - attended_today)
    attendance_pct = (
        round((attended_today / total_students) * 100.0, 1) if total_students > 0 else 0.0
    )

    total_recognition_events = (
        db.query(Attendance)
        .filter(Attendance.recognition_method.in_(["face_auto", "face_confirmed"]))
        .count()
    )

    recent_att_rows = (
        db.query(Attendance, Student, Department)
        .join(Student, Attendance.student_id == Student.id)
        .join(Department, Student.department_id == Department.id)
        .order_by(Attendance.check_in_time.desc())
        .limit(8)
        .all()
    )
    recent_activity = [
        RecentActivityItem(
            id=att.id,
            student_id=stu.student_id,
            student_name=stu.full_name,
            department_name=dept.name,
            status=att.status,
            recognition_method=att.recognition_method,
            confidence_score=att.confidence_score,
            check_in_time=att.check_in_time,
        )
        for att, stu, dept in recent_att_rows
    ]

    recent_stu_rows = (
        db.query(Student, Department)
        .join(Department, Student.department_id == Department.id)
        .order_by(Student.created_at.desc())
        .limit(6)
        .all()
    )
    recent_students = [
        RecentStudentItem(
            id=stu.id,
            student_id=stu.student_id,
            full_name=stu.full_name,
            department_name=dept.name,
            biometric_enrolled=stu.biometric_enrolled,
            created_at=stu.created_at,
        )
        for stu, dept in recent_stu_rows
    ]

    alerts: List[AlertItem] = []
    unenrolled = total_students - enrolled_students
    if unenrolled > 0:
        alerts.append(
            AlertItem(
                severity="warning",
                title="Pending Biometric Enrollment",
                description=f"{unenrolled} active student(s) have not completed face enrollment.",
            )
        )
    if total_students > 0 and attendance_pct < 50.0:
        alerts.append(
            AlertItem(
                severity="alert",
                title="Low Daily Attendance",
                description=f"Today's attendance is {attendance_pct}% ({attended_today}/{total_students}).",
            )
        )
    if late_today > 0:
        alerts.append(
            AlertItem(
                severity="info",
                title="Late Arrivals Recorded",
                description=f"{late_today} student(s) checked in after the late threshold today.",
            )
        )

    total_embeddings = db.query(FaceEmbedding).count()
    active_sessions = (
        db.query(AttendanceSession).filter(AttendanceSession.status == "active").count()
    )

    return DashboardStatsOut(
        total_students=total_students,
        enrolled_students=enrolled_students,
        present_today=present_today,
        late_today=late_today,
        absent_today=absent_today,
        attendance_percentage=attendance_pct,
        total_recognition_events=total_recognition_events,
        weekly_trends=get_weekly_trends(db),
        monthly_trends=get_monthly_trends(db),
        department_attendance=get_department_attendance(db, today),
        recent_activity=recent_activity,
        recent_students=recent_students,
        alerts=alerts,
        system_status={
            "api_healthy": True,
            "database_connected": True,
            "active_sessions": active_sessions,
            "stored_embeddings": total_embeddings,
            "encryption_enabled": True,
        },
    )


REPORT_COLUMNS = [
    "Attendance ID",
    "Student ID",
    "Student Name",
    "Department",
    "Session",
    "Date",
    "Check-In (UTC)",
    "Status",
    "Method",
    "Verification",
    "Similarity Score",
]


def query_attendance_dataframe(
    db: Session,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    department_id: Optional[int] = None,
    student_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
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
    if department_id:
        q = q.filter(Student.department_id == department_id)
    if student_id:
        q = q.filter(Student.student_id == student_id)

    rows = q.order_by(Attendance.date.desc(), Attendance.check_in_time.desc()).all()
    data: List[Dict[str, Any]] = []
    for att, stu, dept, sess in rows:
        data.append(
            {
                "Attendance ID": att.id,
                "Student ID": stu.student_id,
                "Student Name": stu.full_name,
                "Department": dept.name,
                "Session": sess.session_code,
                "Date": att.date.isoformat(),
                "Check-In (UTC)": att.check_in_time.strftime("%Y-%m-%d %H:%M:%S")
                if att.check_in_time
                else "",
                "Status": att.status.upper(),
                "Method": att.recognition_method,
                "Verification": att.verification_status,
                "Similarity Score": round(att.confidence_score, 4)
                if att.confidence_score is not None
                else "",
            }
        )
    return data


def export_attendance_csv(rows: List[Dict[str, Any]]) -> bytes:
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=REPORT_COLUMNS)
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue().encode("utf-8")


def export_attendance_excel(rows: List[Dict[str, Any]]) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Attendance Report"
    ws.append(REPORT_COLUMNS)
    for row in rows:
        ws.append([row.get(col, "") for col in REPORT_COLUMNS])
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output.read()


def export_attendance_pdf(rows: List[Dict[str, Any]], title: str = "FaceTrack AI — Attendance Report") -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), topMargin=28, bottomMargin=28)
    styles = getSampleStyleSheet()
    elements = [
        Paragraph(title, styles["Title"]),
        Spacer(1, 12),
    ]

    if not rows:
        elements.append(Paragraph("No attendance records match the selected filters.", styles["Normal"]))
    else:
        table_data = [REPORT_COLUMNS] + [
            [str(row.get(col, "")) for col in REPORT_COLUMNS] for row in rows
        ]
        table = Table(table_data, repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        elements.append(table)

    doc.build(elements)
    buffer.seek(0)
    return buffer.read()
