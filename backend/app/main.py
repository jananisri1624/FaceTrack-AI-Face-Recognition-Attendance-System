"""FaceTrack AI — FastAPI Main Application Entrypoint."""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import Base, engine
from app.routers import analytics, attendance, auth, face, reports, settings as settings_router, students

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("facetrack")
app_settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing FaceTrack AI database tables if not present...")
    Base.metadata.create_all(bind=engine)
    yield
    logger.info("Shutting down FaceTrack AI.")


app = FastAPI(
    title="FaceTrack AI — Intelligent Attendance Management System",
    description="Production-grade REST API for facial recognition attendance, biometric privacy (DPDP Act 2023), and analytics.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=app_settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

prefix = app_settings.API_V1_PREFIX
app.include_router(auth.router, prefix=prefix)
app.include_router(students.router, prefix=prefix)
app.include_router(face.router, prefix=prefix)
app.include_router(attendance.router, prefix=prefix)
app.include_router(analytics.router, prefix=prefix)
app.include_router(reports.router, prefix=prefix)
app.include_router(settings_router.router, prefix=prefix)


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "service": app_settings.APP_NAME}
