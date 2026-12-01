import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.answer_option import AnswerOption
from app.models.question import Question
from app.models.quiz import Quiz
from app.models.quiz_attempt import AttemptStatus, QuizAttempt
from app.models.student_answer import StudentAnswer
from app.models.student_answer_selection import StudentAnswerSelection
from app.models.user import User
from app.services.quiz_service import get_owned_quiz


def calculate_time_taken_seconds(attempt):
    if attempt.submitted_at is None:
        return None

    elapsed = attempt.submitted_at - attempt.started_at

    return max(0, int(elapsed.total_seconds()))


def list_quiz_results(
    database: Session,
    quiz_id: uuid.UUID,
    admin: User,
):
    quiz = get_owned_quiz(
        database=database,
        quiz_id=quiz_id,
        admin=admin,
    )

    attempts = list(
        database.scalars(
            select(QuizAttempt)
            .where(
                QuizAttempt.quiz_id == quiz.id,
            )
            .order_by(
                QuizAttempt.started_at.desc(),
            )
        ).all()
    )

    completed_attempts = [
        attempt
        for attempt in attempts
        if attempt.status
        in {
            AttemptStatus.SUBMITTED,
            AttemptStatus.AUTO_SUBMITTED,
        }
    ]

    passed_attempts = [
        attempt
        for attempt in completed_attempts
        if attempt.passed is True
    ]

    failed_attempts = [
        attempt
        for attempt in completed_attempts
        if attempt.passed is False
    ]

    percentages = [
        attempt.percentage
        for attempt in completed_attempts
    ]

    average_percentage = (
        round(
            sum(percentages) / len(percentages),
            2,
        )
        if percentages
        else 0.0
    )

    highest_percentage = (
        max(percentages)
        if percentages
        else 0.0
    )

    lowest_percentage = (
        min(percentages)
        if percentages
        else 0.0
    )

    return {
        "quiz": quiz,
        "attempts": attempts,
        "completed_attempts": len(completed_attempts),
        "in_progress_attempts": (
            len(attempts) - len(completed_attempts)
        ),
        "passed_attempts": len(passed_attempts),
        "failed_attempts": len(failed_attempts),
        "average_percentage": average_percentage,
        "highest_percentage": highest_percentage,
        "lowest_percentage": lowest_percentage,
    }


def get_admin_attempt(
    database: Session,
    attempt_id: uuid.UUID,
    admin: User,
):
    attempt = database.scalar(
        select(QuizAttempt)
        .join(QuizAttempt.quiz)
        .options(
            joinedload(QuizAttempt.quiz),
            selectinload(
                QuizAttempt.student_answers
            )
            .selectinload(
                StudentAnswer.selections
            )
            .joinedload(
                StudentAnswerSelection.answer_option
            ),
        )
        .where(
            QuizAttempt.id == attempt_id,
            Quiz.created_by == admin.id,
        )
    )

    if attempt is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hasil percobaan tidak ditemukan.",
        )

    questions = list(
        database.scalars(
            select(Question)
            .options(
                selectinload(
                    Question.answer_options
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

    answers_by_question = {
        answer.question_id: answer
        for answer in attempt.student_answers
    }

    return attempt, questions, answers_by_question