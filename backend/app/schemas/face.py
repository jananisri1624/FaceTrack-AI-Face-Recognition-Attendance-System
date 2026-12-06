"""Pydantic schemas for face enrollment, recognition, and liveness checks."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class BoundingBox(BaseModel):
    x: int
    y: int
    w: int
    h: int


class FaceRegisterRequest(BaseModel):
    student_id: str = Field(..., min_length=2, max_length=64)
    images: List[str] = Field(..., min_length=1, max_length=10)
    consent_given: bool = Field(..., description="Explicit informed consent under DPDP Act 2023")
    purpose: str = Field(
        default="Automated academic attendance verification via encrypted facial embeddings.",
        min_length=10,
        max_length=500,
    )


class FaceRegisterResponse(BaseModel):
    student_id: str
    enrolled_samples: int
    rejected_samples: int
    rejection_reasons: List[str] = []
    model_name: str
    biometric_enrolled: bool
    message: str


class FaceRecognizeRequest(BaseModel):
    image: str = Field(..., min_length=20)
    session_id: Optional[int] = None
    liveness_challenge: Optional[str] = None
    liveness_frames: Optional[List[str]] = None
    auto_mark: bool = True


class FaceRecognizeResponse(BaseModel):
    status: str  # recognized | attendance_recorded | already_marked | low_confidence_confirm | unknown | no_face | multiple_faces | liveness_failed
    message: str
    face_detected: bool
    face_count: int = 0
    bounding_box: Optional[BoundingBox] = None
    student_id: Optional[str] = None
    student_db_id: Optional[int] = None
    student_name: Optional[str] = None
    department_name: Optional[str] = None
    similarity_score: Optional[float] = None
    similarity_note: str = "Cosine similarity score (not a calibrated probability)"
    threshold_used: float
    attendance_status: Optional[str] = None
    liveness_verified: bool = False
    liveness_disclaimer: str = (
        "Prototype-level liveness verification (blink/head-turn check). "
        "Does not replace certified presentation-attack detection hardware or PAD models."
    )
    timestamp: datetime


class FaceConfirmRequest(BaseModel):
    student_id: str = Field(..., min_length=2, max_length=64)
    session_id: Optional[int] = None
    similarity_score: float = Field(..., ge=0.0, le=1.0)
    confirmed: bool
    liveness_challenge: Optional[str] = None
    liveness_verified: bool = False


class LivenessChallengeOut(BaseModel):
    challenge: str  # blink | turn_left | turn_right
    instruction: str
    disclaimer: str


class FaceStatusOut(BaseModel):
    engine_ready: bool
    detector_backend: str
    embedding_model: str
    recognition_threshold: float
    low_confidence_margin: float
    liveness_enabled: bool
    enrolled_students_count: int
    total_embeddings_count: int
