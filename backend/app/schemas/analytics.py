"""Pydantic schemas for dashboard, analytics, settings, and audit logs."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class WeeklyTrendPoint(BaseModel):
    day: str
    date: str
    present: int
    late: int
    absent: int
    attendance_rate: float


class MonthlyTrendPoint(BaseModel):
    label: str
    present: int
    late: int
    absent: int
    attendance_rate: float


class DepartmentAttendancePoint(BaseModel):
    department_id: int
    department_name: str
    department_code: str
    total_students: int
    present_today: int
    attendance_rate: float


class RecentActivityItem(BaseModel):
    id: int
    student_id: str
    student_name: str
    department_name: Optional[str] = None
    status: str
    recognition_method: str
    confidence_score: Optional[float] = None
    check_in_time: datetime


class RecentStudentItem(BaseModel):
    id: int
    student_id: str
    full_name: str
    department_name: Optional[str] = None
    biometric_enrolled: bool
    created_at: datetime


class AlertItem(BaseModel):
    severity: str  # info | warning | alert
    title: str
    description: str


class DashboardStatsOut(BaseModel):
    total_students: int
    enrolled_students: int
    present_today: int
    late_today: int
    absent_today: int
    attendance_percentage: float
    total_recognition_events: int
    weekly_trends: List[WeeklyTrendPoint]
    monthly_trends: List[MonthlyTrendPoint]
    department_attendance: List[DepartmentAttendancePoint]
    recent_activity: List[RecentActivityItem]
    recent_students: List[RecentStudentItem]
    alerts: List[AlertItem]
    system_status: dict


class SystemSettingsOut(BaseModel):
    recognition_threshold: float
    low_confidence_margin: float
    confirm_low_confidence: bool
    liveness_enabled: bool
    liveness_challenge_mode: str
    late_threshold_minutes: int
    biometric_retention_days: int
    face_model_name: str
    updated_at: datetime

    model_config = {"from_attributes": True}


class SystemSettingsUpdate(BaseModel):
    recognition_threshold: Optional[float] = Field(None, ge=0.30, le=0.95)
    low_confidence_margin: Optional[float] = Field(None, ge=0.02, le=0.25)
    confirm_low_confidence: Optional[bool] = None
    liveness_enabled: Optional[bool] = None
    liveness_challenge_mode: Optional[str] = Field(None, pattern="^(random|blink|turn_left|turn_right)$")
    late_threshold_minutes: Optional[int] = Field(None, ge=1, le=120)
    biometric_retention_days: Optional[int] = Field(None, ge=30, le=1825)


class AuditLogOut(BaseModel):
    id: int
    user_id: Optional[int] = None
    username: Optional[str] = None
    action: str
    entity_type: str
    entity_id: Optional[str] = None
    details: Optional[str] = None
    ip_address: Optional[str] = None
    created_at: datetime
