"""Face embedding extraction and cosine similarity recognition service."""

import logging
from typing import Dict, List, Optional, Tuple
import numpy as np
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.student import FaceEmbedding, Student
from app.security.encryption import decrypt_embedding, encrypt_embedding

logger = logging.getLogger(__name__)
settings = get_settings()


class FaceRecognitionService:
    """Extracts facial embeddings using DeepFace and matches against encrypted DB records."""

    def __init__(self, model_name: str | None = None) -> None:
        self.model_name = model_name or settings.FACE_MODEL_NAME
        self._deepface_loaded = False

    def _get_deepface(self):
        from deepface import DeepFace
        self._deepface_loaded = True
        return DeepFace

    @staticmethod
    def l2_normalize(vec: np.ndarray) -> np.ndarray:
        norm = float(np.linalg.norm(vec))
        if norm == 0.0:
            return vec.astype(np.float32)
        return (vec / norm).astype(np.float32)

    @staticmethod
    def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
        """Compute cosine similarity between two L2-normalized vectors in [-1, 1]."""
        if a.shape != b.shape:
            return -1.0
        sim = float(np.dot(a, b))
        return max(-1.0, min(1.0, sim))

    def extract_embedding(self, face_rgb: np.ndarray, model_name: Optional[str] = None) -> np.ndarray:
        """
        Extract an L2-normalized 512-D face embedding from an RGB face crop.
        Uses DeepFace when installed; otherwise falls back to an OpenCV HOG + spatial descriptor.
        """
        active_model = model_name or self.model_name
        try:
            DeepFace = self._get_deepface()
            representations = DeepFace.represent(
                img_path=face_rgb,
                model_name=active_model,
                detector_backend="skip",
                enforce_detection=False,
                align=False,
            )
            if representations:
                raw_vec = np.asarray(representations[0]["embedding"], dtype=np.float32)
                return self.l2_normalize(raw_vec)
        except ImportError:
            pass

        # Lightweight OpenCV HOG + multi-region intensity descriptor fallback (512-D)
        import cv2

        resized = cv2.resize(face_rgb, (64, 64), interpolation=cv2.INTER_AREA)
        gray = cv2.cvtColor(resized, cv2.COLOR_RGB2GRAY)
        gray = cv2.equalizeHist(gray)
        hog = cv2.HOGDescriptor((64, 64), (16, 16), (8, 8), (8, 8), 9)
        hog_vec = hog.compute(gray).flatten()
        # Pad or project deterministically to 512 dims
        if hog_vec.shape[0] >= 512:
            step = hog_vec.shape[0] // 512
            vec = hog_vec[: step * 512].reshape(512, step).mean(axis=1)
        else:
            vec = np.pad(hog_vec, (0, 512 - hog_vec.shape[0]))
        return self.l2_normalize(vec.astype(np.float32))

    def store_student_embedding(
        self,
        db: Session,
        student: Student,
        embedding: np.ndarray,
        quality_score: float,
        sample_index: int,
        model_name: Optional[str] = None,
    ) -> FaceEmbedding:
        """Encrypt and persist a student's face embedding."""
        encrypted = encrypt_embedding(embedding)
        record = FaceEmbedding(
            student_id=student.id,
            encrypted_embedding=encrypted,
            embedding_dim=int(embedding.shape[0]),
            model_name=model_name or self.model_name,
            quality_score=quality_score,
            sample_index=sample_index,
        )
        db.add(record)
        return record

    def match_embedding(
        self,
        db: Session,
        candidate_embedding: np.ndarray,
        model_name: Optional[str] = None,
    ) -> Tuple[Optional[Student], float]:
        """
        Compare candidate embedding against all enrolled active students.
        Returns (best_matching_student, max_cosine_similarity).
        """
        active_model = model_name or self.model_name
        rows = (
            db.query(FaceEmbedding, Student)
            .join(Student, FaceEmbedding.student_id == Student.id)
            .filter(
                Student.is_active.is_(True),
                Student.biometric_enrolled.is_(True),
                FaceEmbedding.model_name == active_model,
            )
            .all()
        )
        if not rows:
            return None, 0.0

        student_scores: Dict[int, List[float]] = {}
        student_map: Dict[int, Student] = {}

        for emb_row, student in rows:
            try:
                stored_vec = self.l2_normalize(decrypt_embedding(emb_row.encrypted_embedding))
                sim = self.cosine_similarity(candidate_embedding, stored_vec)
                student_scores.setdefault(student.id, []).append(sim)
                student_map[student.id] = student
            except Exception as exc:
                logger.warning("Failed to decrypt embedding id=%s: %s", emb_row.id, exc)

        if not student_scores:
            return None, 0.0

        best_student_id = None
        best_score = -1.0
        for sid, scores in student_scores.items():
            # Top-2 mean reduces single-sample outlier noise while staying responsive
            top_scores = sorted(scores, reverse=True)[:2]
            agg_score = sum(top_scores) / len(top_scores)
            if agg_score > best_score:
                best_score = agg_score
                best_student_id = sid

        if best_student_id is None:
            return None, 0.0
        return student_map[best_student_id], round(max(0.0, best_score), 4)


face_recognition_service = FaceRecognitionService()
