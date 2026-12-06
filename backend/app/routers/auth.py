"""Authentication endpoints: login, logout, current user, password change."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, PasswordChangeRequest, TokenResponse, UserOut
from app.security.auth import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.security.rate_limiter import rate_limit_login
from app.services.audit_service import log_audit_event

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()


@router.post("/login", response_model=TokenResponse, dependencies=[Depends(rate_limit_login)])
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = (
        db.query(User)
        .filter((User.username == payload.username) | (User.email == payload.username))
        .first()
    )
    client_ip = request.client.host if request.client else None
    if not user or not verify_password(payload.password, user.hashed_password):
        log_audit_event(
            db=db,
            action="LOGIN_FAILED",
            entity_type="user",
            entity_id=payload.username,
            details={"reason": "Invalid credentials"},
            ip_address=client_ip,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated",
        )

    token = create_access_token({"sub": user.username, "role": user.role})
    log_audit_event(
        db=db,
        action="LOGIN_SUCCESS",
        entity_type="user",
        entity_id=str(user.id),
        user_id=user.id,
        ip_address=client_ip,
    )
    return TokenResponse(
        access_token=token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserOut.model_validate(user),
    )


@router.post("/logout")
def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else None
    log_audit_event(
        db=db,
        action="LOGOUT",
        entity_type="user",
        entity_id=str(current_user.id),
        user_id=current_user.id,
        ip_address=client_ip,
    )
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return UserOut.model_validate(current_user)


@router.post("/change-password")
def change_password(
    payload: PasswordChangeRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )
    current_user.hashed_password = hash_password(payload.new_password)
    db.commit()
    log_audit_event(
        db=db,
        action="PASSWORD_CHANGE",
        entity_type="user",
        entity_id=str(current_user.id),
        user_id=current_user.id,
        ip_address=request.client.host if request.client else None,
    )
    return {"message": "Password updated successfully"}
