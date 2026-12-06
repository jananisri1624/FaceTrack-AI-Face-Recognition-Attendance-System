"""AuditLog and SystemSetting ORM models."""

from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    action: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    entity_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)

    user = relationship("User", back_populates="audit_logs")


class SystemSetting(Base):
    __tablename__ = "system_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    recognition_threshold: Mapped[float] = mapped_column(Float, default=0.58, nullable=False)
    low_confidence_margin: Mapped[float] = mapped_column(Float, default=0.08, nullable=False)
    confirm_low_confidence: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    liveness_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    liveness_challenge_mode: Mapped[str] = mapped_column(String(32), default="random", nullable=False)
    late_threshold_minutes: Mapped[int] = mapped_column(Integer, default=15, nullable=False)
    biometric_retention_days: Mapped[int] = mapped_column(Integer, default=365, nullable=False)
    face_model_name: Mapped[str] = mapped_column(String(64), default="Facenet512", nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )
