import uuid
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import (
    joinedload,
    selectinload,
)

from app.api.dependencies import DatabaseSession
from app.models.question import Question
from app.models.student_answer import StudentAnswer
from app.schemas.student_attempt import (
    AttemptResponse,
    AttemptResultResponse,
    ResultQuestionResponse,
    SaveAnswerRequest,
    SaveAnswerResponse,
    StartAttemptRequest,
    StartAttemptResponse,
    StudentQuestionResponse,
    SubmitAttemptResponse,
)
from app.services.student_attempt_service import (
    build_safe_question,
    load_attempt,
    load_attempt_questions,
    save_answer,
    start_attempt,
    submit_attempt,
    utc_now,
)


router = APIRouter(
    prefix="/api/public",
    tags=["Student Attempts"],
)


AttemptToken = Annotated[
    str,
    Header(
        alias="X-Attempt-Token",
        min_length=20,
    ),
]


@router.post(
    "/quizzes/{quiz_id}/attempts",
    response_model=StartAttemptResponse,
    status_code=status.HTTP_201_CREATED,
)
def start_student_attempt(
    quiz_id: uuid.UUID,
    attempt_data: StartAttemptRequest,
    database: DatabaseSession,
):
    attempt, raw_token, quiz = start_attempt(
        database=database,
        quiz_id=quiz_id,
        attempt_data=attempt_data,
    )

    return StartAttemptResponse(
        attempt_id=attempt.id,
        attempt_token=raw_token,
        student_name=attempt.student_name,
        quiz_title=quiz.title,
        grade=quiz.grade,
        duration_minutes=quiz.duration_minutes,
        started_at=attempt.started_at,
        expires_at=attempt.expires_at,
        server_time=utc_now(),
        status=attempt.status,
    )


@router.get(
    "/attempts/{attempt_id}",
    response_model=AttemptResponse,
)
def get_student_attempt(
    attempt_id: uuid.UUID,
    attempt_token: AttemptToken,
    database: DatabaseSession,
):
    attempt = load_attempt(
        database=database,
        attempt_id=attempt_id,
        raw_token=attempt_token,
    )

    questions = load_attempt_questions(
        database=database,
        attempt=attempt,
    )

    saved_answers = {
        answer.question_id: answer
        for answer in attempt.student_answers
    }

    safe_questions = [
        StudentQuestionResponse.model_validate(
            build_safe_question(
                question=question,
                saved_answer=saved_answers.get(
                    question.id
                ),
            )
        )
        for question in questions
    ]

    return AttemptResponse(
        attempt_id=attempt.id,
        quiz_id=attempt.quiz_id,
        quiz_title=attempt.quiz.title,
        student_name=attempt.student_name,
        student_grade=attempt.student_grade,
        started_at=attempt.started_at,
        expires_at=attempt.expires_at,
        server_time=utc_now(),
        status=attempt.status,
        questions=safe_questions,
    )


@router.put(
    "/attempts/{attempt_id}/answers/{question_id}",
    response_model=SaveAnswerResponse,
)
def save_student_answer(
    attempt_id: uuid.UUID,
    question_id: uuid.UUID,
    answer_data: SaveAnswerRequest,
    attempt_token: AttemptToken,
    database: DatabaseSession,
):
    attempt = load_attempt(
        database=database,
        attempt_id=attempt_id,
        raw_token=attempt_token,
    )

    answer = save_answer(
        database=database,
        attempt=attempt,
        question_id=question_id,
        answer_data=answer_data,
    )

    return SaveAnswerResponse(
        question_id=question_id,
        saved=True,
        saved_at=answer.answered_at,
    )


@router.post(
    "/attempts/{attempt_id}/submit",
    response_model=SubmitAttemptResponse,
)
def submit_student_attempt(
    attempt_id: uuid.UUID,
    attempt_token: AttemptToken,
    database: DatabaseSession,
):
    attempt = load_attempt(
        database=database,
        attempt_id=attempt_id,
        raw_token=attempt_token,
    )

    attempt = submit_attempt(
        database=database,
        attempt=attempt,
    )

    return SubmitAttemptResponse(
        attempt_id=attempt.id,
        status=attempt.status,
        submitted_at=attempt.submitted_at,
        score=attempt.score,
        maximum_score=attempt.maximum_score,
        percentage=attempt.percentage,
        passed=bool(attempt.passed),
    )


@router.get(
    "/attempts/{attempt_id}/result",
    response_model=AttemptResultResponse,
)
def get_student_result(
    attempt_id: uuid.UUID,
    attempt_token: AttemptToken,
    database: DatabaseSession,
):
    attempt = load_attempt(
        database=database,
        attempt_id=attempt_id,
        raw_token=attempt_token,
    )

    if attempt.status == "IN_PROGRESS":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Kuis belum dikumpulkan.",
        )

    questions = list(
        database.scalars(
            select(Question)
            .options(
                selectinload(
                    Question.student_answers
                ),
            )
            .where(
                Question.quiz_id == attempt.quiz_id,
            )
            .order_by(
                Question.display_order.asc(),
            )
        )
        .unique()
        .all()
    )

    answers = list(
        database.scalars(
            select(StudentAnswer).where(
                StudentAnswer.attempt_id == attempt.id,
            )
        ).all()
    )

    answers_by_question = {
        answer.question_id: answer
        for answer in answers
    }

    result_questions = []

    for question in questions:
        answer = answers_by_question.get(question.id)

        result_questions.append(
            ResultQuestionResponse(
                question_id=question.id,
                display_order=question.display_order,
                question_text=question.question_text,
                question_type=question.question_type,
                marks=question.marks,
                marks_awarded=(
                    answer.marks_awarded
                    if answer
                    else 0
                ),
                is_correct=(
                    bool(answer.is_correct)
                    if answer
                    else False
                ),
                explanation=question.explanation,
            )
        )

    return AttemptResultResponse(
        attempt_id=attempt.id,
        quiz_title=attempt.quiz.title,
        student_name=attempt.student_name,
        status=attempt.status,
        submitted_at=attempt.submitted_at,
        score=attempt.score,
        maximum_score=attempt.maximum_score,
        percentage=attempt.percentage,
        passed=bool(attempt.passed),
        questions=result_questions,
    )