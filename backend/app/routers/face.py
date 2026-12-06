"""Face registration, live recognition, liveness challenge, and biometric deletion endpoints."""

import random
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models.student import ConsentRecord, FaceEmbedding, Student
from app.models.user import Department, User
from app.schemas.face import (
    BoundingBox,
    FaceConfirmRequest,
    FaceRecognizeRequest,
    FaceRecognizeResponse,
    FaceRegisterRequest,
    FaceRegisterResponse,
    FaceStatusOut,
    LivenessChallengeOut,
)
from app.security.auth import get_current_user, require_roles
from app.security.rate_limiter import rate_limit_recognition
from app.services.attendance_service import (
    get_or_create_active_session,
    get_or_create_system_settings,
    record_attendance,
)
from app.services.audit_service import log_audit_event
from app.services.face_detection import face_detection_service
from app.services.face_recognition import face_recognition_service

router = APIRouter(prefix="/face", tags=["Face Recognition & Biometrics"])
settings = get_settings()

LIVENESS_INSTRUCTIONS = {
    "blink": "Please blink naturally once while looking at the camera.",
    "turn_left": "Please gently turn your head slightly to the left.",
    "turn_right": "Please gently turn your head slightly to the right.",
}


@router.get("/status", response_model=FaceStatusOut)
def get_face_engine_status(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    sys_settings = get_or_create_system_settings(db)
    enrolled_count = (
        db.query(Student)
        .filter(Student.is_active.is_(True), Student.biometric_enrolled.is_(True))
        .count()
    )
    embeddings_count = db.query(FaceEmbedding).count()
    return FaceStatusOut(
        engine_ready=True,
        detector_backend="opencv-haar",
        embedding_model=sys_settings.face_model_name,
        recognition_threshold=sys_settings.recognition_threshold,
        low_confidence_margin=sys_settings.low_confidence_margin,
        liveness_enabled=sys_settings.liveness_enabled,
        enrolled_students_count=enrolled_count,
        total_embeddings_count=embeddings_count,
    )


@router.get("/liveness-challenge", response_model=LivenessChallengeOut)
def get_liveness_challenge(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    sys_settings = get_or_create_system_settings(db)
    if sys_settings.liveness_challenge_mode in LIVENESS_INSTRUCTIONS:
        challenge = sys_settings.liveness_challenge_mode
    else:
        challenge = random.choice(list(LIVENESS_INSTRUCTIONS.keys()))
    return LivenessChallengeOut(
        challenge=challenge,
        instruction=LIVENESS_INSTRUCTIONS[challenge],
        disclaimer=(
            "Prototype-level liveness verification: basic blink/head-turn motion checks "
            "do not defend against high-resolution video replays or sophisticated spoofing."
        ),
    )


@router.post("/register", response_model=FaceRegisterResponse)
def register_face(
    payload: FaceRegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "operator")),
):
    if not payload.consent_given:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit informed biometric consent is required under DPDP Act 2023 before enrollment.",
        )

    student = db.query(Student).filter(Student.student_id == payload.student_id).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student '{payload.student_id}' not found.",
        )

    sys_settings = get_or_create_system_settings(db)
    client_ip = request.client.host if request.client else None

    enrolled = 0
    rejected = 0
    reasons: list[str] = []

    for idx, img_b64 in enumerate(payload.images):
        try:
            img_bgr = face_detection_service.decode_base64_image(img_b64)
        except ValueError as exc:
            rejected += 1
            reasons.append(f"Sample {idx + 1}: {exc}")
            continue

        inspection = face_detection_service.inspect_enrollment_frame(img_bgr)
        if not inspection.is_valid_single_face:
            rejected += 1
            reasons.append(f"Sample {idx + 1}: {inspection.reason}")
            continue

        face_rgb = face_detection_service.crop_face_rgb(img_bgr, inspection.boxes[0])
        try:
            embedding = face_recognition_service.extract_embedding(
                face_rgb, model_name=sys_settings.face_model_name
            )
        except Exception as exc:
            rejected += 1
            reasons.append(f"Sample {idx + 1}: Embedding extraction error ({exc})")
            continue

        face_recognition_service.store_student_embedding(
            db=db,
            student=student,
            embedding=embedding,
            quality_score=inspection.quality_score,
            sample_index=idx,
            model_name=sys_settings.face_model_name,
        )
        enrolled += 1

    if enrolled == 0:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={
                "message": "No valid face samples could be enrolled.",
                "rejection_reasons": reasons,
            },
        )

    student.biometric_enrolled = True
    consent = ConsentRecord(
        student_id=student.id,
        consent_given=True,
        purpose=payload.purpose,
        retention_policy=f"Retained for up to {sys_settings.biometric_retention_days} days or until revoked.",
        consent_text_version=settings.CONSENT_TEXT_VERSION,
        ip_address=client_ip,
    )
    db.add(consent)
    db.commit()

    log_audit_event(
        db=db,
        action="BIOMETRIC_ENROLL",
        entity_type="student",
        entity_id=str(student.id),
        user_id=current_user.id,
        details={
            "student_id": student.student_id,
            "enrolled_samples": enrolled,
            "rejected_samples": rejected,
            "model_name": sys_settings.face_model_name,
        },
        ip_address=client_ip,
    )

    return FaceRegisterResponse(
        student_id=student.student_id,
        enrolled_samples=enrolled,
        rejected_samples=rejected,
        rejection_reasons=reasons,
        model_name=sys_settings.face_model_name,
        biometric_enrolled=True,
        message=f"Successfully enrolled {enrolled} encrypted face sample(s) for {student.full_name}.",
    )


@router.post(
    "/recognize",
    response_model=FaceRecognizeResponse,
    dependencies=[Depends(rate_limit_recognition)],
)
def recognize_face(
    payload: FaceRecognizeRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "operator")),
):
    sys_settings = get_or_create_system_settings(db)
    now_utc = datetime.now(timezone.utc)
    client_ip = request.client.host if request.client else None

    try:
        img_bgr = face_detection_service.decode_base64_image(payload.image)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    boxes = face_detection_service.detect_faces(img_bgr)
    if len(boxes) == 0:
        return FaceRecognizeResponse(
            status="no_face",
            message="No face detected in frame.",
            face_detected=False,
            face_count=0,
            threshold_used=sys_settings.recognition_threshold,
            timestamp=now_utc,
        )

    x, y, w, h = boxes[0]
    bbox = BoundingBox(x=x, y=y, w=w, h=h)

    if len(boxes) > 1:
        return FaceRecognizeResponse(
            status="multiple_faces",
            message="Multiple faces detected. Please ensure only one person is in front of the camera.",
            face_detected=True,
            face_count=len(boxes),
            bounding_box=bbox,
            threshold_used=sys_settings.recognition_threshold,
            timestamp=now_utc,
        )

    liveness_verified = False
    if sys_settings.liveness_enabled:
        if not payload.liveness_challenge or not payload.liveness_frames:
            return FaceRecognizeResponse(
                status="liveness_failed",
                message="Prototype liveness verification required: complete the on-screen challenge.",
                face_detected=True,
                face_count=1,
                bounding_box=bbox,
                threshold_used=sys_settings.recognition_threshold,
                liveness_verified=False,
                timestamp=now_utc,
            )
        passed, liveness_msg = face_detection_service.verify_prototype_liveness(
            payload.liveness_challenge, payload.liveness_frames
        )
        if not passed:
            return FaceRecognizeResponse(
                status="liveness_failed",
                message=liveness_msg,
                face_detected=True,
                face_count=1,
                bounding_box=bbox,
                threshold_used=sys_settings.recognition_threshold,
                liveness_verified=False,
                timestamp=now_utc,
            )
        liveness_verified = True

    face_rgb = face_detection_service.crop_face_rgb(img_bgr, boxes[0])
    try:
        candidate_embedding = face_recognition_service.extract_embedding(
            face_rgb, model_name=sys_settings.face_model_name
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Embedding extraction failed: {exc}",
        )

    matched_student, similarity = face_recognition_service.match_embedding(
        db=db,
        candidate_embedding=candidate_embedding,
        model_name=sys_settings.face_model_name,
    )

    threshold = sys_settings.recognition_threshold
    low_bound = max(0.0, threshold - sys_settings.low_confidence_margin)

    if matched_student is None or similarity < low_bound:
        return FaceRecognizeResponse(
            status="unknown",
            message="Unknown person — similarity below recognition threshold.",
            face_detected=True,
            face_count=1,
            bounding_box=bbox,
            similarity_score=similarity if matched_student else 0.0,
            threshold_used=threshold,
            liveness_verified=liveness_verified,
            timestamp=now_utc,
        )

    dept = db.query(Department).filter(Department.id == matched_student.department_id).first()

    if similarity < threshold:
        if sys_settings.confirm_low_confidence:
            return FaceRecognizeResponse(
                status="low_confidence_confirm",
                message="Low-confidence match detected. Operator confirmation required before marking.",
                face_detected=True,
                face_count=1,
                bounding_box=bbox,
                student_id=matched_student.student_id,
                student_db_id=matched_student.id,
                student_name=matched_student.full_name,
                department_name=dept.name if dept else None,
                similarity_score=similarity,
                threshold_used=threshold,
                liveness_verified=liveness_verified,
                timestamp=now_utc,
            )
        return FaceRecognizeResponse(
            status="unknown",
            message="Unknown person — similarity below recognition threshold.",
            face_detected=True,
            face_count=1,
            bounding_box=bbox,
            similarity_score=similarity,
            threshold_used=threshold,
            liveness_verified=liveness_verified,
            timestamp=now_utc,
        )

    if not payload.auto_mark:
        return FaceRecognizeResponse(
            status="recognized",
            message=f"Recognized {matched_student.full_name}",
            face_detected=True,
            face_count=1,
            bounding_box=bbox,
            student_id=matched_student.student_id,
            student_db_id=matched_student.id,
            student_name=matched_student.full_name,
            department_name=dept.name if dept else None,
            similarity_score=similarity,
            threshold_used=threshold,
            liveness_verified=liveness_verified,
            timestamp=now_utc,
        )

    session_obj = get_or_create_active_session(
        db=db, session_id=payload.session_id, user_id=current_user.id
    )
    att_record, created = record_attendance(
        db=db,
        student=matched_student,
        session_obj=session_obj,
        recognition_method="face_auto",
        verification_status="liveness_passed" if liveness_verified else "verified",
        confidence_score=similarity,
        liveness_challenge=payload.liveness_challenge,
        liveness_passed=liveness_verified,
        user_id=current_user.id,
        ip_address=client_ip,
    )

    return FaceRecognizeResponse(
        status="attendance_recorded" if created else "already_marked",
        message=(
            f"Attendance recorded for {matched_student.full_name}."
            if created
            else f"Attendance already marked for {matched_student.full_name} in this session."
        ),
        face_detected=True,
        face_count=1,
        bounding_box=bbox,
        student_id=matched_student.student_id,
        student_db_id=matched_student.id,
        student_name=matched_student.full_name,
        department_name=dept.name if dept else None,
        similarity_score=similarity,
        threshold_used=threshold,
        attendance_status=att_record.status,
        liveness_verified=liveness_verified,
        timestamp=now_utc,
    )


@router.post("/confirm")
def confirm_low_confidence_match(
    payload: FaceConfirmRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "operator")),
):
    if not payload.confirmed:
        return {"status": "rejected", "message": "Low-confidence match rejected by operator."}

    student = db.query(Student).filter(Student.student_id == payload.student_id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    session_obj = get_or_create_active_session(
        db=db, session_id=payload.session_id, user_id=current_user.id
    )
    att_record, created = record_attendance(
        db=db,
        student=student,
        session_obj=session_obj,
        recognition_method="face_confirmed",
        verification_status="operator_confirmed",
        confidence_score=payload.similarity_score,
        liveness_challenge=payload.liveness_challenge,
        liveness_passed=payload.liveness_verified,
        user_id=current_user.id,
        ip_address=request.client.host if request.client else None,
    )
    return {
        "status": "attendance_recorded" if created else "already_marked",
        "attendance_id": att_record.id,
        "student_id": student.student_id,
        "student_name": student.full_name,
        "message": (
            f"Confirmed attendance for {student.full_name}."
            if created
            else f"Attendance was already marked for {student.full_name} in this session."
        ),
    }


@router.delete("/{student_id}")
def delete_biometric_data(
    student_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "operator")),
):
    student = db.query(Student).filter(Student.student_id == student_id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    deleted_count = (
        db.query(FaceEmbedding).filter(FaceEmbedding.student_id == student.id).delete()
    )
    student.biometric_enrolled = False

    active_consents = (
        db.query(ConsentRecord)
        .filter(ConsentRecord.student_id == student.id, ConsentRecord.revoked_at.is_(None))
        .all()
    )
    now_utc = datetime.now(timezone.utc)
    for c in active_consents:
        c.revoked_at = now_utc

    db.commit()

    log_audit_event(
        db=db,
        action="BIOMETRIC_DELETE",
        entity_type="student",
        entity_id=str(student.id),
        user_id=current_user.id,
        details={"student_id": student_id, "deleted_embeddings": deleted_count},
        ip_address=request.client.host if request.client else None,
    )
    return {
        "message": f"Deleted {deleted_count} biometric embedding(s) and revoked consent for {student_id}.",
        "deleted_embeddings": deleted_count,
    }
