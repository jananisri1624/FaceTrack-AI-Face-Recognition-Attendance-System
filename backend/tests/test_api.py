"""Comprehensive API & service tests for FaceTrack AI."""

import numpy as np
from app.services.face_detection import FaceDetectionResult, face_detection_service
from app.services.face_recognition import face_recognition_service
from tests.conftest import make_dummy_jpeg_b64


def _login(client, username: str, password: str) -> dict:
    res = client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_authentication_and_me(client):
    bad = client.post("/api/auth/login", json={"username": "admin", "password": "wrong"})
    assert bad.status_code == 401

    unauth = client.get("/api/auth/me")
    assert unauth.status_code == 401

    headers = _login(client, "admin", "Admin@1234")
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["username"] == "admin"
    assert me.json()["role"] == "admin"


def test_student_registration_and_duplicate_prevention(client):
    headers = _login(client, "admin", "Admin@1234")
    payload = {
        "student_id": "STU-101",
        "full_name": "Synthetic Student One",
        "email": "stu101@university.edu",
        "department_id": 1,
        "course": "B.Tech CSE",
        "year": 3,
        "phone": "+91-9000000001",
    }
    res = client.post("/api/students", json=payload, headers=headers)
    assert res.status_code == 201, res.text
    assert res.json()["student_id"] == "STU-101"

    dup = client.post("/api/students", json=payload, headers=headers)
    assert dup.status_code == 409


def test_face_enrollment_validation_and_biometric_deletion(client, monkeypatch):
    headers = _login(client, "admin", "Admin@1234")
    client.post(
        "/api/students",
        json={
            "student_id": "STU-201",
            "full_name": "Synthetic Student Two",
            "email": "stu201@university.edu",
            "department_id": 1,
            "course": "B.Tech CSE",
            "year": 2,
        },
        headers=headers,
    )
    img_b64 = make_dummy_jpeg_b64()

    # Consent required
    no_consent = client.post(
        "/api/face/register",
        json={"student_id": "STU-201", "images": [img_b64], "consent_given": False},
        headers=headers,
    )
    assert no_consent.status_code == 400

    # No-face rejection
    monkeypatch.setattr(
        face_detection_service,
        "inspect_enrollment_frame",
        lambda _: FaceDetectionResult(0, [], 0.0, False, "No face detected in frame."),
    )
    no_face = client.post(
        "/api/face/register",
        json={"student_id": "STU-201", "images": [img_b64], "consent_given": True},
        headers=headers,
    )
    assert no_face.status_code == 422

    # Valid single-face enrollment
    monkeypatch.setattr(
        face_detection_service,
        "inspect_enrollment_frame",
        lambda _: FaceDetectionResult(1, [(10, 10, 100, 100)], 0.91, True, None),
    )
    vec = np.ones(512, dtype=np.float32)
    vec /= np.linalg.norm(vec)
    monkeypatch.setattr(
        face_recognition_service,
        "extract_embedding",
        lambda face_rgb, model_name=None: vec,
    )

    ok_res = client.post(
        "/api/face/register",
        json={"student_id": "STU-201", "images": [img_b64, img_b64], "consent_given": True},
        headers=headers,
    )
    assert ok_res.status_code == 200, ok_res.text
    assert ok_res.json()["enrolled_samples"] == 2
    assert ok_res.json()["biometric_enrolled"] is True

    # Delete biometric data
    del_res = client.delete("/api/face/STU-201", headers=headers)
    assert del_res.status_code == 200
    assert del_res.json()["deleted_embeddings"] == 2


def test_recognition_threshold_unknown_rejection_and_duplicate_attendance(client, monkeypatch):
    headers = _login(client, "admin", "Admin@1234")
    client.post(
        "/api/students",
        json={
            "student_id": "STU-301",
            "full_name": "Synthetic Student Three",
            "email": "stu301@university.edu",
            "department_id": 1,
            "course": "B.Tech CSE",
            "year": 4,
        },
        headers=headers,
    )
    img_b64 = make_dummy_jpeg_b64()

    enrolled_vec = np.zeros(512, dtype=np.float32)
    enrolled_vec[0] = 1.0

    monkeypatch.setattr(
        face_detection_service,
        "inspect_enrollment_frame",
        lambda _: FaceDetectionResult(1, [(10, 10, 100, 100)], 0.95, True, None),
    )
    monkeypatch.setattr(
        face_detection_service,
        "detect_faces",
        lambda _: [(10, 10, 100, 100)],
    )
    monkeypatch.setattr(
        face_recognition_service,
        "extract_embedding",
        lambda face_rgb, model_name=None: enrolled_vec,
    )

    client.post(
        "/api/face/register",
        json={"student_id": "STU-301", "images": [img_b64], "consent_given": True},
        headers=headers,
    )

    # 1. Exact match -> attendance_recorded
    rec1 = client.post("/api/face/recognize", json={"image": img_b64}, headers=headers)
    assert rec1.status_code == 200
    assert rec1.json()["status"] == "attendance_recorded"
    assert rec1.json()["student_id"] == "STU-301"

    # 2. Second scan in same session -> already_marked (duplicate prevention)
    rec2 = client.post("/api/face/recognize", json={"image": img_b64}, headers=headers)
    assert rec2.status_code == 200
    assert rec2.json()["status"] == "already_marked"

    # 3. Orthogonal vector -> unknown person rejected
    unknown_vec = np.zeros(512, dtype=np.float32)
    unknown_vec[1] = 1.0
    monkeypatch.setattr(
        face_recognition_service,
        "extract_embedding",
        lambda face_rgb, model_name=None: unknown_vec,
    )
    rec3 = client.post("/api/face/recognize", json={"image": img_b64}, headers=headers)
    assert rec3.status_code == 200
    assert rec3.json()["status"] == "unknown"


def test_authorization_reporting_and_audit_correction(client):
    admin_headers = _login(client, "admin", "Admin@1234")
    op_headers = _login(client, "operator", "Operator@1234")

    stu = client.post(
        "/api/students",
        json={
            "student_id": "STU-401",
            "full_name": "Synthetic Student Four",
            "email": "stu401@university.edu",
            "department_id": 1,
            "course": "B.Tech CSE",
            "year": 1,
        },
        headers=op_headers,
    )
    assert stu.status_code == 201

    # Operator can mark manual attendance
    att = client.post(
        "/api/attendance/mark",
        json={"student_id": "STU-401", "status": "present"},
        headers=op_headers,
    )
    assert att.status_code == 201
    att_id = att.json()["id"]

    # Operator cannot delete student or update settings (admin-only)
    del_attempt = client.delete(f"/api/students/{stu.json()['id']}", headers=op_headers)
    assert del_attempt.status_code == 403
    set_attempt = client.put("/api/settings", json={"recognition_threshold": 0.65}, headers=op_headers)
    assert set_attempt.status_code == 403

    # Admin can correct attendance
    corr = client.put(
        f"/api/attendance/{att_id}",
        json={"status": "late", "reason": "Verified gate entry log"},
        headers=admin_headers,
    )
    assert corr.status_code == 200
    assert corr.json()["status"] == "late"

    # Analytics & Exports
    dash = client.get("/api/analytics/dashboard", headers=admin_headers)
    assert dash.status_code == 200
    assert dash.json()["total_students"] == 1

    csv_res = client.get("/api/reports/csv", headers=admin_headers)
    assert csv_res.status_code == 200
    assert "STU-401" in csv_res.text

    xlsx_res = client.get("/api/reports/excel", headers=admin_headers)
    assert xlsx_res.status_code == 200
    assert len(xlsx_res.content) > 100

    pdf_res = client.get("/api/reports/pdf", headers=admin_headers)
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF")
