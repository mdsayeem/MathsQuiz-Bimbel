from fastapi import APIRouter

from app.api.dependencies import DatabaseSession
from app.schemas.public_quiz import PublicQuizLookupResponse
from app.services.public_quiz_service import (
    get_public_quiz_by_code,
)


router = APIRouter(
    prefix="/api/public/quizzes",
    tags=["Public Quizzes"],
)


@router.get(
    "/code/{quiz_code}",
    response_model=PublicQuizLookupResponse,
)
def find_public_quiz(
    quiz_code: str,
    database: DatabaseSession,
):
    quiz, question_count, total_marks = (
        get_public_quiz_by_code(
            database=database,
            quiz_code=quiz_code,
        )
    )

    return PublicQuizLookupResponse(
        id=quiz.id,
        title=quiz.title,
        description=quiz.description,
        grade=quiz.grade,
        duration_minutes=quiz.duration_minutes,
        passing_percentage=quiz.passing_percentage,
        quiz_code=quiz.quiz_code,
        question_count=question_count,
        total_marks=total_marks,
    )