import uuid
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.api.dependencies import DatabaseSession
from app.models.question import Question
from app.models.student_answer import StudentAnswer
from app.schemas.student_attempt import AdvanceQuestionResponse, AttemptResponse, AttemptResultResponse, ResultQuestionResponse, SaveAnswerRequest, SaveAnswerResponse, StartAttemptRequest, StartAttemptResponse, StudentQuestionResponse, SubmitAttemptResponse
from app.services.student_attempt_service import advance_question, build_safe_question, load_attempt, load_attempt_questions, save_answer, start_attempt, submit_attempt, utc_now

router = APIRouter(prefix="/api/public", tags=["Student Attempts"])
AttemptToken = Annotated[str, Header(alias="X-Attempt-Token", min_length=20)]


@router.post("/quizzes/{quiz_id}/attempts", response_model=StartAttemptResponse, status_code=201)
def start_student_attempt(quiz_id: uuid.UUID, attempt_data: StartAttemptRequest, database: DatabaseSession):
    attempt, raw_token, quiz = start_attempt(database, quiz_id, attempt_data)
    return StartAttemptResponse(
        attempt_id=attempt.id, attempt_token=raw_token, student_name=attempt.student_name,
        quiz_title=quiz.title, grade=quiz.grade, duration_minutes=quiz.duration_minutes,
        timer_mode=quiz.timer_mode, total_questions=len(quiz.questions),
        current_question_order=attempt.current_question_order, started_at=attempt.started_at,
        expires_at=attempt.expires_at, question_started_at=attempt.question_started_at,
        question_expires_at=attempt.question_expires_at, server_time=utc_now(), status=attempt.status,
    )


@router.get("/attempts/{attempt_id}", response_model=AttemptResponse)
def get_student_attempt(attempt_id: uuid.UUID, attempt_token: AttemptToken, database: DatabaseSession):
    attempt = load_attempt(database, attempt_id, attempt_token)
    questions = load_attempt_questions(database, attempt)
    saved = {answer.question_id: answer for answer in attempt.student_answers}
    safe = [StudentQuestionResponse.model_validate(build_safe_question(question, saved.get(question.id))) for question in questions]
    total_questions = database.scalar(select(Question).where(Question.quiz_id == attempt.quiz_id).with_only_columns(__import__('sqlalchemy').func.count(Question.id))) or 0
    return AttemptResponse(
        attempt_id=attempt.id, quiz_id=attempt.quiz_id, quiz_title=attempt.quiz.title,
        student_name=attempt.student_name, student_grade=attempt.student_grade,
        timer_mode=attempt.quiz.timer_mode, total_questions=total_questions,
        current_question_order=attempt.current_question_order, started_at=attempt.started_at,
        expires_at=attempt.expires_at, question_started_at=attempt.question_started_at,
        question_expires_at=attempt.question_expires_at, server_time=utc_now(),
        status=attempt.status, questions=safe,
    )


@router.put("/attempts/{attempt_id}/answers/{question_id}", response_model=SaveAnswerResponse)
def save_student_answer(attempt_id: uuid.UUID, question_id: uuid.UUID, answer_data: SaveAnswerRequest, attempt_token: AttemptToken, database: DatabaseSession):
    attempt = load_attempt(database, attempt_id, attempt_token)
    answer = save_answer(database, attempt, question_id, answer_data)
    return SaveAnswerResponse(question_id=question_id, saved=True, saved_at=answer.answered_at)


@router.post("/attempts/{attempt_id}/next-question", response_model=AdvanceQuestionResponse)
def next_student_question(attempt_id: uuid.UUID, attempt_token: AttemptToken, database: DatabaseSession):
    attempt = load_attempt(database, attempt_id, attempt_token)
    question = advance_question(database, attempt)
    if question is None:
        return AdvanceQuestionResponse(completed=True, status=attempt.status, current_question_order=attempt.current_question_order, question_started_at=None, question_expires_at=None, server_time=utc_now(), question=None)
    refreshed = load_attempt(database, attempt_id, attempt_token)
    saved = next((answer for answer in refreshed.student_answers if answer.question_id == question.id), None)
    safe = StudentQuestionResponse.model_validate(build_safe_question(question, saved))
    return AdvanceQuestionResponse(completed=False, status=refreshed.status, current_question_order=refreshed.current_question_order, question_started_at=refreshed.question_started_at, question_expires_at=refreshed.question_expires_at, server_time=utc_now(), question=safe)


@router.post("/attempts/{attempt_id}/submit", response_model=SubmitAttemptResponse)
def submit_student_attempt(attempt_id: uuid.UUID, attempt_token: AttemptToken, database: DatabaseSession):
    attempt = load_attempt(database, attempt_id, attempt_token)
    attempt = submit_attempt(database, attempt)
    return SubmitAttemptResponse(attempt_id=attempt.id, status=attempt.status, submitted_at=attempt.submitted_at, score=attempt.score, maximum_score=attempt.maximum_score, percentage=attempt.percentage, passed=bool(attempt.passed))


@router.get("/attempts/{attempt_id}/result", response_model=AttemptResultResponse)
def get_student_result(attempt_id: uuid.UUID, attempt_token: AttemptToken, database: DatabaseSession):
    attempt = load_attempt(database, attempt_id, attempt_token)
    if attempt.status == "IN_PROGRESS":
        raise HTTPException(status_code=409, detail="Kuis belum dikumpulkan.")
    questions = list(database.scalars(select(Question).where(Question.quiz_id == attempt.quiz_id).order_by(Question.display_order)).all())
    answers = list(database.scalars(select(StudentAnswer).where(StudentAnswer.attempt_id == attempt.id)).all())
    answer_map = {answer.question_id: answer for answer in answers}
    result_questions = []
    for question in questions:
        answer = answer_map.get(question.id)
        result_questions.append(ResultQuestionResponse(question_id=question.id, display_order=question.display_order, question_text=question.question_text, question_type=question.question_type, marks=question.marks, marks_awarded=answer.marks_awarded if answer else 0, is_correct=bool(answer.is_correct) if answer else False, explanation=question.explanation))
    return AttemptResultResponse(attempt_id=attempt.id, quiz_title=attempt.quiz.title, student_name=attempt.student_name, status=attempt.status, submitted_at=attempt.submitted_at, score=attempt.score, maximum_score=attempt.maximum_score, percentage=attempt.percentage, passed=bool(attempt.passed), questions=result_questions)
