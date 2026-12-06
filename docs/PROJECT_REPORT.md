# FaceTrack AI — Project & Architecture Report

## 1. Executive Summary
FaceTrack AI is an intelligent attendance management system designed to automate classroom and organizational attendance using computer vision and deep facial embeddings while maintaining strict biometric privacy, auditability, and role-based access control.

## 2. System Architecture
- **Presentation Layer (Frontend):** React 18 + TypeScript + Vite SPA styled with Tailwind CSS (`#0B1020` dark navy SaaS theme) and Recharts for interactive telemetry. Webcam capture runs natively in the browser via `navigator.mediaDevices.getUserMedia`.
- **Application Layer (Backend):** Modular FastAPI REST API with Pydantic v2 schema validation, sliding-window rate limiting on sensitive endpoints (`/api/auth/login`, `/api/face/recognize`), and RBAC (`admin`, `operator`).
- **Computer Vision & ML Layer:**
  - **Face Detection & Quality:** OpenCV Haar Cascades (`haarcascade_frontalface_default.xml`, `haarcascade_eye_tree_eyeglasses.xml`) validate single-face presence, minimum face dimensions, brightness bounds, and Laplacian sharpness variance.
  - **Embedding Extraction & Matching:** DeepFace (`Facenet512` by default) extracts 512-dimensional L2-normalized facial embeddings compared via cosine similarity against enrolled templates. Similarity scores are explicitly treated as cosine similarity metrics rather than calibrated probabilities.
- **Data & Security Layer:** SQLAlchemy 2.0 + Alembic migrations supporting SQLite (development) and PostgreSQL (production). Passwords are hashed with `bcrypt` and biometric embeddings are encrypted at rest using Fernet symmetric encryption (`cryptography.fernet`).

## 3. Privacy & DPDP Act, 2023 Alignment
- **Data Minimization:** Raw facial photographs are discarded after embedding extraction; only encrypted numerical vectors are persisted.
- **Explicit Consent:** Enrollment requires an affirmative `consent_given` flag recorded in `consent_records` with purpose, retention policy, and consent version.
- **Right to Erasure:** `DELETE /api/face/{student_id}` deletes all stored embeddings for a student and timestamps consent revocation in an immutable audit log.

## 4. Testing & Verification
Automated backend tests (`pytest`) cover authentication, RBAC authorization, duplicate student prevention, biometric consent enforcement, no-face rejection, recognition thresholding, unknown-face rejection, duplicate-attendance prevention per session, audited attendance corrections, and CSV/Excel/PDF report exports. Frontend TypeScript compilation and Vite production bundling are verified via `tsc && vite build`.

## 5. Known Limitations
1. **Prototype-Level Liveness Verification:** The current blink and head-turn checks use multi-frame OpenCV heuristics. As explicitly disclosed in the UI and API, this prototype check does not defend against high-resolution video replays, 3D masks, or sophisticated presentation attacks; production deployments should integrate a dedicated PAD (Presentation Attack Detection) model or depth/IR sensor.
2. **Lighting & Pose Sensitivity:** Haar cascade detection is sensitive to extreme side profiles or severe backlighting, which is mitigated during enrollment by quality checks and multi-angle sampling.
3. **First-Run Weight Download:** DeepFace downloads model weights (e.g., `Facenet512`) on first inference if not already cached locally.
