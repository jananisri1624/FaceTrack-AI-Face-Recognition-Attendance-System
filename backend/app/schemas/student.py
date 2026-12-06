"""Pydantic schemas for students, departments, and consent records."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field


class DepartmentBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=128)
    code: str = Field(..., min_length=2, max_length=32)
    description: Optional[str] = None


class DepartmentCreate(DepartmentBase):
    pass


class DepartmentOut(DepartmentBase):
    id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class StudentCreate(BaseModel):
    student_id: str = Field(..., min_length=2, max_length=64)
    full_name: str = Field(..., min_length=2, max_length=128)
    email: EmailStr
    department_id: int
    course: str = Field(..., min_length=2, max_length=128)
    year: int = Field(..., ge=1, le=6)
    phone: Optional[str] = Field(None, max_length=32)


class StudentUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=128)
    email: Optional[EmailStr] = None
    department_id: Optional[int] = None
    course: Optional[str] = Field(None, min_length=2, max_length=128)
    year: Optional[int] = Field(None, ge=1, le=6)
    phone: Optional[str] = Field(None, max_length=32)
    is_active: Optional[bool] = None


class ConsentOut(BaseModel):
    id: int
    consent_given: bool
    purpose: str
    retention_policy: str
    consent_text_version: str
    consented_at: datetime
    revoked_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class StudentOut(BaseModel):
    id: int
    student_id: str
    full_name: str
    email: EmailStr
    department_id: int
    department_name: Optional[str] = None
    department_code: Optional[str] = None
    course: str
    year: int
    phone: Optional[str] = None
    is_active: bool
    biometric_enrolled: bool
    attendance_percentage: float = 0.0
    embedding_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class StudentDetailOut(StudentOut):
    latest_consent: Optional[ConsentOut] = None
    total_attendance_days: int = 0
    present_days: int = 0
    late_days: int = 0
