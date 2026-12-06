"""OpenCV face detection, image quality validation, and prototype liveness checks."""

import base64
from dataclasses import dataclass
from typing import List, Optional, Tuple
import cv2
import numpy as np


@dataclass
class FaceDetectionResult:
    face_count: int
    boxes: List[Tuple[int, int, int, int]]  # (x, y, w, h)
    quality_score: float
    is_valid_single_face: bool
    reason: Optional[str] = None


class FaceDetectionService:
    """Handles base64 decoding, Haar-cascade face/eye detection, quality checks, and prototype liveness."""

    def __init__(self) -> None:
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )
        self.eye_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_eye_tree_eyeglasses.xml"
        )

    @staticmethod
    def decode_base64_image(data_url: str) -> np.ndarray:
        """Decode a base64 or data-URL image into an OpenCV BGR numpy array."""
        if not data_url:
            raise ValueError("Empty image payload")
        encoded = data_url.split(",", 1)[1] if "," in data_url else data_url
        try:
            raw_bytes = base64.b64decode(encoded)
        except Exception as exc:
            raise ValueError("Invalid base64 image encoding") from exc
        arr = np.frombuffer(raw_bytes, dtype=np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img is None or img.size == 0:
            raise ValueError("Unable to decode image bytes")
        return img

    def detect_faces(self, image_bgr: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """Detect frontal faces in a BGR image and return sorted (x, y, w, h) boxes."""
        gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
        gray = cv2.equalizeHist(gray)
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(60, 60),
        )
        if len(faces) == 0:
            return []
        # Sort largest face first
        boxes = [tuple(map(int, box)) for box in faces]
        boxes.sort(key=lambda b: b[2] * b[3], reverse=True)
        return boxes

    def evaluate_face_quality(
        self, image_bgr: np.ndarray, box: Tuple[int, int, int, int]
    ) -> Tuple[float, Optional[str]]:
        """Evaluate sharpness and brightness of a detected face region."""
        x, y, w, h = box
        if w < 60 or h < 60:
            return 0.0, "Face is too small; please move closer to the camera."

        roi_gray = cv2.cvtColor(image_bgr[y : y + h, x : x + w], cv2.COLOR_BGR2GRAY)
        brightness = float(np.mean(roi_gray))
        if brightness < 35.0:
            return 0.2, "Lighting is too dark; please improve front lighting."
        if brightness > 230.0:
            return 0.2, "Image is overexposed; reduce direct glare."

        lap_var = float(cv2.Laplacian(roi_gray, cv2.CV_64F).var())
        if lap_var < 20.0:
            return 0.3, "Image is too blurry; please hold still."

        # Normalized heuristic quality score in [0, 1]
        sharpness_norm = min(1.0, lap_var / 250.0)
        brightness_norm = 1.0 - min(1.0, abs(brightness - 128.0) / 128.0)
        size_norm = min(1.0, (w * h) / (180.0 * 180.0))
        score = round(0.5 * sharpness_norm + 0.25 * brightness_norm + 0.25 * size_norm, 3)
        return score, None

    def inspect_enrollment_frame(self, image_bgr: np.ndarray) -> FaceDetectionResult:
        """Validate that an enrollment frame contains exactly one clear face."""
        boxes = self.detect_faces(image_bgr)
        if len(boxes) == 0:
            return FaceDetectionResult(
                face_count=0,
                boxes=[],
                quality_score=0.0,
                is_valid_single_face=False,
                reason="No face detected in frame.",
            )
        if len(boxes) > 1:
            return FaceDetectionResult(
                face_count=len(boxes),
                boxes=boxes,
                quality_score=0.0,
                is_valid_single_face=False,
                reason="Multiple faces detected; only one person may appear during enrollment.",
            )
        quality, reason = self.evaluate_face_quality(image_bgr, boxes[0])
        return FaceDetectionResult(
            face_count=1,
            boxes=boxes,
            quality_score=quality,
            is_valid_single_face=reason is None,
            reason=reason,
        )

    def crop_face_rgb(
        self, image_bgr: np.ndarray, box: Tuple[int, int, int, int], margin: float = 0.15
    ) -> np.ndarray:
        """Crop face with margin and convert to RGB for embedding extraction."""
        h_img, w_img = image_bgr.shape[:2]
        x, y, w, h = box
        dx = int(w * margin)
        dy = int(h * margin)
        x1 = max(0, x - dx)
        y1 = max(0, y - dy)
        x2 = min(w_img, x + w + dx)
        y2 = min(h_img, y + h + dy)
        crop_bgr = image_bgr[y1:y2, x1:x2]
        return cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2RGB)

    def verify_prototype_liveness(
        self,
        challenge: str,
        frames_b64: Optional[List[str]],
    ) -> Tuple[bool, str]:
        """
        Prototype-level liveness verification using multi-frame eye/head-motion heuristics.
        NOTE: Basic blink/head-turn checks do NOT defend against high-resolution video replays
        or sophisticated spoofing attacks.
        """
        if not frames_b64 or len(frames_b64) < 2:
            return False, "Liveness check requires multiple live frames during the challenge."

        decoded_frames = []
        for f in frames_b64[:6]:
            try:
                decoded_frames.append(self.decode_base64_image(f))
            except ValueError:
                continue

        if len(decoded_frames) < 2:
            return False, "Insufficient valid frames for liveness verification."

        if challenge == "blink":
            eye_counts = []
            for frame in decoded_frames:
                boxes = self.detect_faces(frame)
                if not boxes:
                    continue
                x, y, w, h = boxes[0]
                upper_face = cv2.cvtColor(
                    frame[y : y + int(h * 0.6), x : x + w], cv2.COLOR_BGR2GRAY
                )
                eyes = self.eye_cascade.detectMultiScale(
                    upper_face, scaleFactor=1.1, minNeighbors=4, minSize=(18, 18)
                )
                eye_counts.append(len(eyes))
            if len(eye_counts) >= 2 and (max(eye_counts) >= 1 and min(eye_counts) == 0):
                return True, "Prototype blink liveness check passed."
            # Also allow subtle eye-count drop (e.g., 2 -> 1 or 0)
            if len(eye_counts) >= 2 and (max(eye_counts) - min(eye_counts) >= 1):
                return True, "Prototype blink liveness check passed."
            return False, "Blink not detected across live frames. Please blink naturally."

        if challenge in ("turn_left", "turn_right"):
            centers_x = []
            for frame in decoded_frames:
                boxes = self.detect_faces(frame)
                if not boxes:
                    continue
                x, _, w, _ = boxes[0]
                frame_w = frame.shape[1]
                centers_x.append((x + w / 2.0) / max(1, frame_w))

            if len(centers_x) < 2:
                return False, "Face lost during head-turn liveness check."

            delta = centers_x[-1] - centers_x[0]
            min_shift = 0.035
            if challenge == "turn_left" and abs(delta) >= min_shift:
                return True, "Prototype head-turn liveness check passed."
            if challenge == "turn_right" and abs(delta) >= min_shift:
                return True, "Prototype head-turn liveness check passed."
            return False, f"Insufficient head movement detected for '{challenge}'."

        return False, f"Unsupported liveness challenge: {challenge}"


face_detection_service = FaceDetectionService()
