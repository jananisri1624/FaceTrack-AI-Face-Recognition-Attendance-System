"""Pytest fixtures for FaceTrack AI backend tests using an isolated SQLite test database."""

import base64
import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app
from app.models.audit import SystemSetting
from app.models.user import Department, User
from app.security.auth import hash_password

TEST_DB_URL = "sqlite:///./test_facetrack.db"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})


@event.listens_for(engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db_session():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()

    db.add(SystemSetting(liveness_enabled=False, recognition_threshold=0.75, low_confidence_margin=0.10))
    db.add(
        User(
            username="admin",
            email="admin@facetrack.edu",
            full_name="Test Admin",
            hashed_password=hash_password("Admin@1234"),
            role="admin",
            is_active=True,
        )
    )
    db.add(
        User(
            username="operator",
            email="operator@facetrack.edu",
            full_name="Test Operator",
            hashed_password=hash_password("Operator@1234"),
            role="operator",
            is_active=True,
        )
    )
    db.add(Department(name="Computer Science", code="CSE"))
    db.commit()

    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="function")
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def make_dummy_jpeg_b64(width: int = 200, height: int = 200) -> str:
    img = np.full((height, width, 3), 128, dtype=np.uint8)
    ok, buf = cv2.imencode(".jpg", img)
    assert ok
    return "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode("utf-8")
