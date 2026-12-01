from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.question import Question
from app.models.quiz import Quiz, QuizStatus


def normalize_quiz_code(
    quiz_code: str,
):
    return quiz_code.strip().upper()


def get_public_quiz_by_code(
    database: Session,
    quiz_code: str,
):
    normalized_code = normalize_quiz_code(
        quiz_code
    )

    quiz = database.scalar(
        select(Quiz).where(
            func.upper(Quiz.quiz_code) == normalized_code,
            Quiz.status == QuizStatus.PUBLISHED,
        )
    )

    if quiz is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                "Kode kuis tidak ditemukan "
                "atau kuis sudah ditutup."
            ),
        )

    question_data = database.execute(
        select(
            func.count(Question.id),
            func.coalesce(
                func.sum(Question.marks),
                0,
            ),
        ).where(
            Question.quiz_id == quiz.id,
        )
    ).one()

    question_count = question_data[0]
    total_marks = question_data[1]

    return quiz, question_count, total_marks