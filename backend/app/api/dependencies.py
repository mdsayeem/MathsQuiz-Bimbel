import uuid
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.user import User, UserRole


bearer_scheme = HTTPBearer(
    auto_error=False,
)

DatabaseSession = Annotated[
    Session,
    Depends(get_db),
]


def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
    database: DatabaseSession,
) -> User:
    authentication_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token tidak valid atau telah kedaluwarsa.",
        headers={
            "WWW-Authenticate": "Bearer",
        },
    )

    if credentials is None:
        raise authentication_error

    try:
        payload = decode_access_token(
            credentials.credentials,
        )

        if payload.get("type") != "access":
            raise authentication_error

        subject = payload.get("sub")

        if not subject:
            raise authentication_error

        user_id = uuid.UUID(subject)

    except (
        jwt.InvalidTokenError,
        ValueError,
    ) as exception:
        raise authentication_error from exception

    user = database.scalar(
        select(User).where(
            User.id == user_id,
        )
    )

    if user is None:
        raise authentication_error

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Akun Admin tidak aktif.",
        )

    return user


CurrentUser = Annotated[
    User,
    Depends(get_current_user),
]


def require_admin(
    current_user: CurrentUser,
) -> User:
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Akses Admin diperlukan.",
        )

    return current_user


CurrentAdmin = Annotated[
    User,
    Depends(require_admin),
]