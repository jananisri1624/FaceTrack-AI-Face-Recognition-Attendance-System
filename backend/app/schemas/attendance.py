"""Pydantic schemas for attendance records and sessions."""

from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, Field


class AttendanceSessionCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=128)
    department_id: Optional[int] = None
    session_date: Optional[date] = None


class AttendanceSessionOut(BaseModel):
    id: int
    session_code: str
    name: str
    department_id: Optional[int] = None
    department_name: Optional[str] = None
    session_date: date
    start_time: datetime
    end_time: Optional[datetime] = None
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class AttendanceMarkRequest(BaseModel):
    student_id: str = Field(..., min_length=2, max_length=64)
    session_id: Optional[int] = None
    status: str = Field(default="present", pattern="^(present|late|absent)$")
    notes: Optional[str] = Field(None, max_length=500)


class AttendanceCorrectionRequest(BaseModel):
    status: str = Field(..., pattern="^(present|late|absent)$")
    reason: str = Field(..., min_length=5, max_length=500)
    check_out_time: Optional[datetime] = None


class AttendanceOut(BaseModel):
    id: int
    student_db_id: int
    student_id: str
    student_name: str
    department_name: Optional[str] = None
    session_id: int
    session_code: Optional[str] = None
    session_name: Optional[str] = None
    date: date
    check_in_time: datetime
    check_out_time: Optional[datetime] = None
    status: str
    recognition_method: str
    verification_status: str
    confidence_score: Optional[float] = None
    liveness_challenge: Optional[str] = None
    liveness_passed: bool
    notes: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}
