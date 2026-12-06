"""Export all ORM models for Alembic and application use."""

from app.models.user import User, Department
from app.models.student import Student, FaceEmbedding, ConsentRecord
from app.models.attendance import AttendanceSession, Attendance
from app.models.audit import AuditLog, SystemSetting

__all__ = [
    "User",
    "Department",
    "Student",
    "FaceEmbedding",
    "ConsentRecord",
    "AttendanceSession",
    "Attendance",
    "AuditLog",
    "SystemSetting",
]
