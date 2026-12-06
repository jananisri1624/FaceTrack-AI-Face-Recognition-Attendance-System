"""
Database initialization & synthetic demo seed script for FaceTrack AI.

All seeded records are clearly synthetic demo data for local development and testing.
No real biometric data is included.
"""

import os
import sys
from datetime import date, datetime, timedelta, timezone
import numpy as np

# Ensure backend/ is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

from app.database import Base, SessionLocal, engine
from app.models.attendance import Attendance, AttendanceSession
from app.models.audit import SystemSetting
from app.models.student import ConsentRecord, FaceEmbedding, Student
from app.models.user import Department, User
from app.security.auth import hash_password
from app.security.encryption import encrypt_embedding


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # 1. System Settings
        if not db.query(SystemSetting).first():
            db.add(SystemSetting())
            db.commit()

        # 2. Users (Admin & Operator)
        admin = db.query(User).filter(User.username == "admin").first()
        if not admin:
            admin = User(
                username="admin",
                email="admin@facetrack.edu",
                full_name="Dr. Aarav Sharma (Demo Admin)",
                hashed_password=hash_password("Admin@1234"),
                role="admin",
                is_active=True,
            )
            db.add(admin)

        operator = db.query(User).filter(User.username == "operator").first()
        if not operator:
            operator = User(
                username="operator",
                email="operator@facetrack.edu",
                full_name="Priya Nair (Demo Operator)",
                hashed_password=hash_password("Operator@1234"),
                role="operator",
                is_active=True,
            )
            db.add(operator)
        db.commit()
        db.refresh(admin)

        # 3. Departments
        dept_specs = [
            ("Computer Science & Engineering", "CSE", "AI, ML, and Software Systems"),
            ("Electronics & Communication", "ECE", "Embedded Systems & Signal Processing"),
            ("Mechanical Engineering", "ME", "Robotics & Thermal Engineering"),
            ("Data Science & AI", "DSAI", "Applied Statistics & Deep Learning"),
        ]
        departments = {}
        for name, code, desc in dept_specs:
            d = db.query(Department).filter(Department.code == code).first()
            if not d:
                d = Department(name=name, code=code, description=desc)
                db.add(d)
                db.commit()
                db.refresh(d)
            departments[code] = d

        # 4. Synthetic Demo Students
        demo_students = [
            ("STU-2026-001", "Ananya Verma (Demo)", "ananya.demo@university.edu", "CSE", "B.Tech CSE", 4, "+91-9800000001", True),
            ("STU-2026-002", "Rohan Deshmukh (Demo)", "rohan.demo@university.edu", "CSE", "B.Tech CSE", 4, "+91-9800000002", True),
            ("STU-2026-003", "Meera Iyer (Demo)", "meera.demo@university.edu", "DSAI", "B.Tech DSAI", 3, "+91-9800000003", True),
            ("STU-2026-004", "Kabir Malhotra (Demo)", "kabir.demo@university.edu", "ECE", "B.Tech ECE", 3, "+91-9800000004", True),
            ("STU-2026-005", "Sneha Kulkarni (Demo)", "sneha.demo@university.edu", "DSAI", "M.Tech AI", 2, "+91-9800000005", True),
            ("STU-2026-006", "Vikramaditya Rao (Demo)", "vikram.demo@university.edu", "ME", "B.Tech ME", 2, "+91-9800000006", False),
            ("STU-2026-007", "Ishita Chatterjee (Demo)", "ishita.demo@university.edu", "CSE", "B.Tech CSE", 1, "+91-9800000007", True),
            ("STU-2026-008", "Arjun Menon (Demo)", "arjun.demo@university.edu", "ECE", "B.Tech ECE", 4, "+91-9800000008", False),
        ]

        student_objs = []
        rng = np.random.default_rng(42)
        for sid, name, email, dept_code, course, year, phone, enrolled in demo_students:
            s = db.query(Student).filter(Student.student_id == sid).first()
            if not s:
                s = Student(
                    student_id=sid,
                    full_name=name,
                    email=email,
                    department_id=departments[dept_code].id,
                    course=course,
                    year=year,
                    phone=phone,
                    is_active=True,
                    biometric_enrolled=enrolled,
                )
                db.add(s)
                db.commit()
                db.refresh(s)

                if enrolled:
                    # Store synthetic unit-norm placeholder embeddings (for demo DB completeness)
                    vec = rng.normal(size=512).astype(np.float32)
                    vec /= np.linalg.norm(vec)
                    db.add(
                        FaceEmbedding(
                            student_id=s.id,
                            encrypted_embedding=encrypt_embedding(vec),
                            embedding_dim=512,
                            model_name="Facenet512",
                            quality_score=0.92,
                            sample_index=0,
                        )
                    )
                    db.add(
                        ConsentRecord(
                            student_id=s.id,
                            consent_given=True,
                            purpose="Synthetic demo seed record for FaceTrack AI evaluation.",
                            retention_policy="Retained for up to 365 days or until revoked.",
                            consent_text_version="v1.0-DPDP-2023",
                        )
                    )
                    db.commit()
            student_objs.append(s)

        # 5. Seed 7 days of sessions & attendance if empty
        if db.query(AttendanceSession).count() == 0:
            today = date.today()
            for day_offset in range(6, -1, -1):
                d = today - timedelta(days=day_offset)
                code = f"SES-{d.strftime('%Y%m%d')}-01"
                start_dt = datetime(d.year, d.month, d.day, 9, 0, 0, tzinfo=timezone.utc)
                sess = AttendanceSession(
                    session_code=code,
                    name=f"Morning Lecture Session ({d.isoformat()})",
                    session_date=d,
                    start_time=start_dt,
                    status="active" if day_offset == 0 else "closed",
                    created_by=admin.id,
                )
                db.add(sess)
                db.commit()
                db.refresh(sess)

                for idx, stu in enumerate(student_objs):
                    # Leave some absent on today & past days for realistic analytics
                    if day_offset == 0 and idx in (5, 7):
                        continue
                    if day_offset > 0 and (idx + day_offset) % 5 == 0:
                        continue
                    status_val = "late" if (idx + day_offset) % 4 == 0 else "present"
                    check_in = start_dt + timedelta(minutes=20 if status_val == "late" else 4 + idx)
                    db.add(
                        Attendance(
                            student_id=stu.id,
                            session_id=sess.id,
                            date=d,
                            check_in_time=check_in,
                            status=status_val,
                            recognition_method="face_auto" if stu.biometric_enrolled else "manual",
                            verification_status="liveness_passed" if stu.biometric_enrolled else "manual_override",
                            confidence_score=0.84 if stu.biometric_enrolled else None,
                            liveness_challenge="blink" if stu.biometric_enrolled else None,
                            liveness_passed=stu.biometric_enrolled,
                        )
                    )
                db.commit()

        print("Database seeded successfully with synthetic demo records.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
