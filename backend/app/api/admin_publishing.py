import uuid

from fastapi import APIRouter

from app.api.dependencies import CurrentAdmin, DatabaseSession
from app.schemas.quiz import QuizResponse
from app.services.publishing_service import (
    close_quiz,
    publish_quiz,
)


router = APIRouter(
    prefix="/api/admin/quizzes",
    tags=["Admin Quiz Publishing"],
)


@router.post(
    "/{quiz_id}/publish",
    response_model=QuizResponse,
)
def publish_admin_quiz(
    quiz_id: uuid.UUID,
    database: DatabaseSession,
    current_admin: CurrentAdmin,
):
    quiz = publish_quiz(
        database=database,
        quiz_id=quiz_id,
        admin=current_admin,
    )

    return QuizResponse.model_validate(quiz)


@router.post(
    "/{quiz_id}/close",
    response_model=QuizResponse,
)
def close_admin_quiz(
    quiz_id: uuid.UUID,
    database: DatabaseSession,
    current_admin: CurrentAdmin,
):
    quiz = close_quiz(
        database=database,
        quiz_id=quiz_id,
        admin=current_admin,
    )

    return QuizResponse.model_validate(quiz)