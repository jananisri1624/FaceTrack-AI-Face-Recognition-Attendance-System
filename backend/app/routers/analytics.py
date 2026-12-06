"""Analytics endpoints backed by live database queries."""

from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.analytics import (
    DashboardStatsOut,
    DepartmentAttendancePoint,
    MonthlyTrendPoint,
    WeeklyTrendPoint,
)
from app.security.auth import get_current_user
from app.services.analytics_service import (
    get_dashboard_stats,
    get_department_attendance,
    get_monthly_trends,
    get_weekly_trends,
)

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/dashboard", response_model=DashboardStatsOut)
def dashboard_analytics(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return get_dashboard_stats(db)


@router.get("/weekly", response_model=List[WeeklyTrendPoint])
def weekly_analytics(
    days: int = Query(7, ge=1, le=30),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return get_weekly_trends(db, days=days)


@router.get("/monthly", response_model=List[MonthlyTrendPoint])
def monthly_analytics(
    weeks: int = Query(6, ge=1, le=24),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return get_monthly_trends(db, weeks=weeks)


@router.get("/departments", response_model=List[DepartmentAttendancePoint])
def department_analytics(
    target_date: Optional[date] = Query(None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return get_department_attendance(db, target_date=target_date)
