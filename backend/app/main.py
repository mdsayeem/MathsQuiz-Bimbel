from fastapi import (
    Depends,
    FastAPI,
)
from fastapi.middleware.cors import (
    CORSMiddleware,
)
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.admin_media import (
    router as admin_media_router,
)
from app.api.admin_publishing import (
    router as admin_publishing_router,
)
from app.api.admin_questions import (
    router as admin_questions_router,
)
from app.api.admin_quizzes import (
    router as admin_quizzes_router,
)
from app.api.admin_results import (
    router as admin_results_router,
)
from app.api.auth import (
    router as auth_router,
)
from app.api.public_quizzes import (
    router as public_quizzes_router,
)
from app.api.student_attempts import (
    router as student_attempts_router,
)
from app.core.config import settings
from app.core.database import get_db


app = FastAPI(
    title=(
        f"{settings.app_name} API"
    ),
    description=(
        "Timed mathematics quiz "
        "platform for school students "
        "in Kelas 1-6."
    ),
    version="1.1.0",
    debug=settings.debug,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=(
        settings.allowed_frontend_urls
    ),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(
    admin_quizzes_router
)
app.include_router(
    admin_questions_router
)
app.include_router(
    admin_media_router
)
app.include_router(
    admin_publishing_router
)
app.include_router(
    admin_results_router
)
app.include_router(
    public_quizzes_router
)
app.include_router(
    student_attempts_router
)


@app.get(
    "/",
    tags=["Application"],
)
def root():
    return {
        "message": (
            "Selamat datang di "
            "MathQuest Indonesia!"
        ),
        "status": "online",
    }


@app.get(
    "/api/health",
    tags=["Health"],
)
def health_check():
    return {
        "status": "healthy",
        "application": (
            f"{settings.app_name} API"
        ),
        "version": app.version,
        "environment": (
            settings.environment
        ),
    }


@app.get(
    "/api/health/database",
    tags=["Health"],
)
def database_health_check(
    database: Session = Depends(
        get_db
    ),
):
    database_name = (
        database.execute(
            text(
                "SELECT "
                "current_database()"
            )
        ).scalar_one()
    )

    postgres_version = (
        database.execute(
            text(
                "SHOW server_version"
            )
        ).scalar_one()
    )

    return {
        "status": "healthy",
        "database": database_name,
        "postgres_version": (
            postgres_version
        ),
    }