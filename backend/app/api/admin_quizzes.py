import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response, status

from app.api.dependencies import CurrentAdmin, DatabaseSession
from app.models.quiz import QuizStatus
from app.schemas.quiz import (
    QuizCreate,
    QuizListResponse,
    QuizResponse,
    QuizUpdate,
)
from app.services.quiz_service import (
    create_quiz,
    delete_quiz,
    get_owned_quiz,
    list_quizzes,
    update_quiz,
)


router = APIRouter(
    prefix="/api/admin/quizzes",
    tags=["Admin Quizzes"],
)


@router.post(
    "",
    response_model=QuizResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_admin_quiz(
    quiz_data: QuizCreate,
    database: DatabaseSession,
    current_admin: CurrentAdmin,
) -> QuizResponse:
    quiz = create_quiz(
        database=database,
        quiz_data=quiz_data,
        admin=current_admin,
    )

    return QuizResponse.model_validate(quiz)


@router.get(
    "",
    response_model=QuizListResponse,
)
def get_admin_quizzes(
    database: DatabaseSession,
    current_admin: CurrentAdmin,
    page: Annotated[
        int,
        Query(ge=1),
    ] = 1,
    page_size: Annotated[
        int,
        Query(ge=1, le=100),
    ] = 20,
    quiz_status: QuizStatus | None = None,
    grade: Annotated[
        int | None,
        Query(ge=1, le=6),
    ] = None,
) -> QuizListResponse:
    quizzes, total = list_quizzes(
        database=database,
        admin=current_admin,
        page=page,
        page_size=page_size,
        quiz_status=quiz_status,
        grade=grade,
    )

    return QuizListResponse(
        items=[
            QuizResponse.model_validate(quiz)
            for quiz in quizzes
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{quiz_id}",
    response_model=QuizResponse,
)
def get_admin_quiz(
    quiz_id: uuid.UUID,
    database: DatabaseSession,
    current_admin: CurrentAdmin,
) -> QuizResponse:
    quiz = get_owned_quiz(
        database=database,
        quiz_id=quiz_id,
        admin=current_admin,
    )

    return QuizResponse.model_validate(quiz)


@router.patch(
    "/{quiz_id}",
    response_model=QuizResponse,
)
def update_admin_quiz(
    quiz_id: uuid.UUID,
    quiz_data: QuizUpdate,
    database: DatabaseSession,
    current_admin: CurrentAdmin,
) -> QuizResponse:
    quiz = get_owned_quiz(
        database=database,
        quiz_id=quiz_id,
        admin=current_admin,
    )

    updated_quiz = update_quiz(
        database=database,
        quiz=quiz,
        quiz_data=quiz_data,
    )

    return QuizResponse.model_validate(
        updated_quiz
    )


@router.delete(
    "/{quiz_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_admin_quiz(
    quiz_id: uuid.UUID,
    database: DatabaseSession,
    current_admin: CurrentAdmin,
) -> Response:
    quiz = get_owned_quiz(
        database=database,
        quiz_id=quiz_id,
        admin=current_admin,
    )

    delete_quiz(
        database=database,
        quiz=quiz,
    )

    return Response(
        status_code=status.HTTP_204_NO_CONTENT,
    )