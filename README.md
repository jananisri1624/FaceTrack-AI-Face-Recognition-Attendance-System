<div align="center">

# FaceTrack AI – Face Recognition Attendance System

**An AI-powered, privacy-first attendance management application built with Python, FastAPI, OpenCV, and React.**

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.6-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-3.4-06B6D4?logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

<br/>

<img src="docs/assets/banner.jpg" alt="FaceTrack AI — Face Recognition Attendance System" width="100%" />

</div>

---

## Overview

**FaceTrack AI** simplifies traditional attendance management through real-time facial recognition technology. Designed as a full-stack commercial-grade SaaS platform, it automates biometric enrollment, live webcam recognition, duplicate-prevented attendance recording, executive analytics, and multi-format reporting while encrypting biometric templates at rest.

## Demo Video

Watch the end-to-end walkthrough of FaceTrack AI (login, executive dashboard, live face recognition, student management, attendance logs, and report exports):

https://github.com/jananisri1624/FaceTrack-AI-Face-Recognition-Attendance-System/raw/main/docs/assets/demo.mp4

## Key Features

- **Face Detection & Recognition:** OpenCV Haar face/eye detection with DeepFace (`Facenet512`) and OpenCV HOG descriptor fallback.
- **Student Registration & Multi-Sample Enrollment:** Live webcam capture with quality checks (single-face enforcement, blur, brightness) and zero raw photo storage.
- **Prototype-Level Liveness Verification:** Randomized blink and head-turn challenges validated across live frames.
- **Automated Attendance Recording:** Duplicate session prevention enforced via database unique constraint on `(student_id, session_id)`.
- **Date-wise & Department-wise History:** Filterable attendance logs, manual entry, and admin-authorized corrections with immutable audit logging.
- **Executive Analytics Dashboard:** Live database-driven KPI cards, weekly/monthly trends, and department-wise attendance charts.
- **Multi-Format Exports:** One-click CSV, Excel (`.xlsx`), and PDF attendance report generation.
- **Security & Privacy (DPDP Act, 2023):** JWT + `bcrypt` authentication, RBAC (`admin` / `operator`), Fernet-encrypted embeddings, explicit consent tracking, and biometric deletion.

## Technology Stack

- **Programming Languages:** Python 3.11+, TypeScript
- **Computer Vision & AI/ML:** OpenCV, NumPy, DeepFace (optional `Facenet512`)
- **Backend:** FastAPI, Uvicorn, SQLAlchemy 2.0, Alembic
- **Database:** SQLite (Development), PostgreSQL-compatible (Production)
- **Frontend:** React 18, Vite, Tailwind CSS, Recharts, Axios
- **Security:** PyJWT, `bcrypt`, `cryptography` (Fernet)

## Project Architecture

1. **Student Registration & Consent:** Capture student metadata and explicit DPDP Act 2023 biometric consent.
2. **Face Image Capture:** Multi-angle webcam sampling with real-time quality validation.
3. **Face Detection:** Single-face detection and ROI cropping via OpenCV.
4. **Embedding Extraction & Encryption:** 512-D L2-normalized embeddings encrypted with Fernet AES-128 (raw photos discarded).
5. **Live Recognition & Liveness:** Cosine similarity matching against enrolled templates with configurable threshold and low-confidence human confirmation.
6. **Attendance Verification & Storage:** Duplicate-prevented check-in recording with session tracking and audit logs.
7. **Analytics & Reporting:** Real-time dashboard visualizations and CSV/Excel/PDF exports.

## Installation

Clone the repository:

```bash
git clone https://github.com/jananisri1624/FaceTrack-AI-Face-Recognition-Attendance-System.git
cd FaceTrack-AI-Face-Recognition-Attendance-System/facetrack-ai
```

### 1. Backend Setup

```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
alembic upgrade head
python ..\scripts\seed_db.py
uvicorn app.main:app --reload
```

- **Backend API:** `http://127.0.0.1:8000`
- **Swagger Docs:** `http://127.0.0.1:8000/docs`

### 2. Frontend Setup

Open a second terminal:

```bash
cd facetrack-ai/frontend
npm install
npm run dev
```

- **Frontend App:** `http://localhost:5173`
- **Synthetic Demo Credentials:** `admin` / `Admin@1234` or `operator` / `Operator@1234`

## Project Structure

```text
facetrack-ai/
├── backend/
│   ├── alembic/                  # Database migrations
│   ├── app/
│   │   ├── models/               # SQLAlchemy ORM models (9 tables)
│   │   ├── routers/              # REST API endpoints
│   │   ├── schemas/              # Pydantic validation schemas
│   │   ├── security/             # JWT, bcrypt, Fernet encryption, rate limiter
│   │   ├── services/             # Face detection, recognition, attendance, analytics
│   │   ├── config.py
│   │   ├── database.py
│   │   └── main.py
│   ├── tests/                    # Pytest integration suite
│   ├── .env.example
│   ├── requirements.txt
│   └── requirements-deepface.txt
├── frontend/
│   ├── src/
│   │   ├── context/
│   │   ├── hooks/
│   │   ├── layouts/
│   │   ├── pages/
│   │   ├── services/
│   │   └── types/
│   └── package.json
├── docs/
│   ├── assets/banner.jpg         # Project showcase banner
│   ├── API_DOCUMENTATION.md      # REST API reference
│   └── PROJECT_REPORT.md         # Architecture & methodology report
├── scripts/
│   └── seed_db.py                # Synthetic demo database seeder
├── .gitignore
└── README.md
```

## Testing

```bash
# Backend integration tests
cd facetrack-ai/backend
.\venv\Scripts\python.exe -m pytest -v

# Frontend build & unit tests
cd facetrack-ai/frontend
npm run build
npm test
```

## Future Enhancements

- Certified Presentation Attack Detection (PAD) hardware/model integration
- Multi-camera RTSP stream support
- Automated email and SMS absentee notifications
- Docker Compose & cloud deployment manifests

## Privacy and Security

Facial data is sensitive biometric information. FaceTrack AI obtains explicit informed consent before enrollment, encrypts facial embeddings at rest using Fernet symmetric encryption, never stores raw face photographs, and supports immediate biometric deletion and consent revocation in alignment with the Digital Personal Data Protection Act, 2023. Personal `.env` files, databases, and biometric datasets are excluded via `.gitignore`.

## Author

**Janani Sri B**  
Computer Science Engineering Student  
GitHub: [https://github.com/jananisri1624](https://github.com/jananisri1624)

*Made by Janani Sri B with ♥*

## License

MIT License
