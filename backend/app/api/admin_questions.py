import uuid

from fastapi import APIRouter, Response, status

from app.api.dependencies import CurrentAdmin, DatabaseSession
from app.schemas.question import (
    QuestionCreate,
    QuestionListResponse,
    QuestionResponse,
    QuestionUpdate,
)
from app.services.question_service import (
    create_question,
    delete_question,
    get_owned_question,
    list_questions,
    update_question,
)


router = APIRouter(
    prefix="/api/admin",
    tags=["Admin Questions"],
)


@router.post(
    "/quizzes/{quiz_id}/questions",
    response_model=QuestionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_admin_question(
    quiz_id: uuid.UUID,
    question_data: QuestionCreate,
    database: DatabaseSession,
    current_admin: CurrentAdmin,
):
    question = create_question(
        database=database,
        quiz_id=quiz_id,
        question_data=question_data,
        admin=current_admin,
    )

    return QuestionResponse.model_validate(question)


@router.get(
    "/quizzes/{quiz_id}/questions",
    response_model=QuestionListResponse,
)
def get_admin_questions(
    quiz_id: uuid.UUID,
    database: DatabaseSession,
    current_admin: CurrentAdmin,
):
    questions = list_questions(
        database=database,
        quiz_id=quiz_id,
        admin=current_admin,
    )

    return QuestionListResponse(
        items=[
            QuestionResponse.model_validate(question)
            for question in questions
        ],
        total=len(questions),
    )


@router.get(
    "/questions/{question_id}",
    response_model=QuestionResponse,
)
def get_admin_question(
    question_id: uuid.UUID,
    database: DatabaseSession,
    current_admin: CurrentAdmin,
):
    question = get_owned_question(
        database=database,
        question_id=question_id,
        admin=current_admin,
    )

    return QuestionResponse.model_validate(question)


@router.patch(
    "/questions/{question_id}",
    response_model=QuestionResponse,
)
def update_admin_question(
    question_id: uuid.UUID,
    question_data: QuestionUpdate,
    database: DatabaseSession,
    current_admin: CurrentAdmin,
):
    question = get_owned_question(
        database=database,
        question_id=question_id,
        admin=current_admin,
    )

    updated_question = update_question(
        database=database,
        question=question,
        question_data=question_data,
        admin=current_admin,
    )

    return QuestionResponse.model_validate(updated_question)


@router.delete(
    "/questions/{question_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_admin_question(
    question_id: uuid.UUID,
    database: DatabaseSession,
    current_admin: CurrentAdmin,
):
    question = get_owned_question(
        database=database,
        question_id=question_id,
        admin=current_admin,
    )

    delete_question(
        database=database,
        question=question,
    )

    return Response(
        status_code=status.HTTP_204_NO_CONTENT,
    )