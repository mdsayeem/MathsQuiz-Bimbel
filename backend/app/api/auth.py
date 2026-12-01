from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, select

from app.api.dependencies import CurrentUser, DatabaseSession
from app.core.config import settings
from app.core.security import create_access_token, verify_password
from app.models.user import User
from app.schemas.auth import LoginRequest, TokenResponse, UserResponse


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"],
)


@router.post(
    "/login",
    response_model=TokenResponse,
)
def login(
    login_data: LoginRequest,
    database: DatabaseSession,
) -> TokenResponse:
    normalized_email = login_data.email.lower().strip()

    user = database.scalar(
        select(User).where(
            func.lower(User.email) == normalized_email,
        )
    )

    if user is None or not verify_password(
        login_data.password,
        user.password_hash,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email atau kata sandi salah.",
            headers={
                "WWW-Authenticate": "Bearer",
            },
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Akun Admin tidak aktif.",
        )

    access_token = create_access_token(
        subject=str(user.id),
        additional_claims={
            "role": user.role.value,
        },
    )

    return TokenResponse(
        access_token=access_token,
        expires_in=(
            settings.access_token_expire_minutes * 60
        ),
        user=UserResponse.model_validate(user),
    )


@router.get(
    "/me",
    response_model=UserResponse,
)
def get_authenticated_user(
    current_user: CurrentUser,
) -> UserResponse:
    return UserResponse.model_validate(current_user)