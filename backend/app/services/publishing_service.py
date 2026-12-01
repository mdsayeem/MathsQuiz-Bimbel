import secrets
import string
import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import (
    Session,
    joinedload,
    selectinload,
)

from app.models.question import Question, QuestionType
from app.models.quiz import Quiz, QuizStatus
from app.models.user import User
from app.services.quiz_service import get_owned_quiz


CODE_CHARACTERS = string.ascii_uppercase + string.digits


def get_quiz_with_questions(
    database: Session,
    quiz_id: uuid.UUID,
    admin: User,
):
    quiz = database.scalar(
        select(Quiz)
        .options(
            selectinload(Quiz.questions).selectinload(
                Question.answer_options
            ),
            selectinload(Quiz.questions).joinedload(
                Question.numeric_answer
            ),
            selectinload(Quiz.questions).selectinload(
                Question.accepted_text_answers
            ),
        )
        .where(
            Quiz.id == quiz_id,
            Quiz.created_by == admin.id,
        )
    )

    if quiz is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Kuis tidak ditemukan.",
        )

    return quiz


def publish_quiz(
    database: Session,
    quiz_id: uuid.UUID,
    admin: User,
):
    quiz = get_quiz_with_questions(
        database=database,
        quiz_id=quiz_id,
        admin=admin,
    )

    if quiz.status != QuizStatus.DRAFT:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Hanya kuis berstatus DRAFT "
                "yang dapat dipublikasikan."
            ),
        )

    validation_errors = validate_quiz_for_publication(
        quiz
    )

    if validation_errors:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "message": (
                    "Kuis belum siap dipublikasikan."
                ),
                "errors": validation_errors,
            },
        )

    quiz.quiz_code = generate_unique_quiz_code(
        database=database,
        grade=quiz.grade,
    )

    quiz.status = QuizStatus.PUBLISHED
    quiz.published_at = datetime.now(timezone.utc)

    database.commit()
    database.refresh(quiz)

    return quiz


def close_quiz(
    database: Session,
    quiz_id: uuid.UUID,
    admin: User,
):
    quiz = get_owned_quiz(
        database=database,
        quiz_id=quiz_id,
        admin=admin,
    )

    if quiz.status != QuizStatus.PUBLISHED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Hanya kuis berstatus PUBLISHED "
                "yang dapat ditutup."
            ),
        )

    quiz.status = QuizStatus.CLOSED

    database.commit()
    database.refresh(quiz)

    return quiz


def generate_unique_quiz_code(
    database: Session,
    grade: int,
):
    for _ in range(20):
        random_part = "".join(
            secrets.choice(CODE_CHARACTERS)
            for _ in range(4)
        )

        quiz_code = f"MATH{grade}-{random_part}"

        existing_code = database.scalar(
            select(Quiz.id).where(
                Quiz.quiz_code == quiz_code,
            )
        )

        if existing_code is None:
            return quiz_code

    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail=(
            "Kode kuis tidak dapat dibuat. "
            "Silakan coba lagi."
        ),
    )


def validate_quiz_for_publication(
    quiz: Quiz,
):
    errors = []

    if not quiz.questions:
        errors.append(
            "Kuis harus memiliki minimal satu pertanyaan."
        )

        return errors

    if len(quiz.questions) > 100:
        errors.append(
            "Kuis tidak boleh memiliki lebih dari 100 pertanyaan."
        )

    expected_orders = list(
        range(1, len(quiz.questions) + 1)
    )

    actual_orders = sorted(
        question.display_order
        for question in quiz.questions
    )

    if actual_orders != expected_orders:
        errors.append(
            "Urutan pertanyaan harus dimulai dari 1 "
            "dan tidak boleh memiliki jarak."
        )

    for question in quiz.questions:
        question_errors = validate_question(
            question
        )

        for question_error in question_errors:
            errors.append(
                f"Soal {question.display_order}: "
                f"{question_error}"
            )

    return errors


def validate_question(
    question: Question,
):
    errors = []

    if not question.question_text.strip():
        errors.append(
            "Teks pertanyaan wajib diisi."
        )

    if question.marks < 1 or question.marks > 100:
        errors.append(
            "Nilai soal harus antara 1 dan 100."
        )

    if question.image_url and not question.image_alt_text:
        errors.append(
            "Deskripsi gambar wajib diisi."
        )

    if question.question_type in {
        QuestionType.SINGLE_CHOICE,
        QuestionType.MULTIPLE_CHOICE,
        QuestionType.TRUE_FALSE,
    }:
        errors.extend(
            validate_option_question(question)
        )

    elif question.question_type == QuestionType.NUMERIC:
        if question.numeric_answer is None:
            errors.append(
                "Jawaban numerik belum dikonfigurasi."
            )

        elif question.numeric_answer.tolerance < 0:
            errors.append(
                "Toleransi jawaban tidak boleh negatif."
            )

    elif question.question_type in {
        QuestionType.SHORT_TEXT,
        QuestionType.FILL_BLANK,
    }:
        if not question.accepted_text_answers:
            errors.append(
                "Minimal satu jawaban teks harus diberikan."
            )

    elif question.question_type == QuestionType.MATCHING:
        pairs = (
            question.structured_config or {}
        ).get("pairs", [])

        if len(pairs) < 2:
            errors.append(
                "Pertanyaan MATCHING harus memiliki "
                "minimal dua pasangan."
            )

    elif question.question_type == QuestionType.ORDERING:
        items = (
            question.structured_config or {}
        ).get("correct_order", [])

        if len(items) < 2:
            errors.append(
                "Pertanyaan ORDERING harus memiliki "
                "minimal dua item."
            )

    else:
        errors.append(
            "Jenis pertanyaan tidak dikenali."
        )

    return errors


def validate_option_question(
    question: Question,
):
    errors = []
    options = question.answer_options

    if question.question_type == QuestionType.TRUE_FALSE:
        if len(options) != 2:
            errors.append(
                "TRUE_FALSE harus memiliki tepat dua pilihan."
            )

    elif len(options) < 2 or len(options) > 6:
        errors.append(
            "Pertanyaan pilihan harus memiliki "
            "2 sampai 6 pilihan."
        )

    normalized_options = [
        option.option_text.strip().casefold()
        for option in options
    ]

    if any(not value for value in normalized_options):
        errors.append(
            "Pilihan jawaban tidak boleh kosong."
        )

    if len(normalized_options) != len(
        set(normalized_options)
    ):
        errors.append(
            "Pilihan jawaban tidak boleh sama."
        )

    correct_count = sum(
        option.is_correct
        for option in options
    )

    if question.question_type in {
        QuestionType.SINGLE_CHOICE,
        QuestionType.TRUE_FALSE,
    }:
        if correct_count != 1:
            errors.append(
                "Harus ada tepat satu jawaban benar."
            )

    if question.question_type == QuestionType.MULTIPLE_CHOICE:
        if correct_count < 2:
            errors.append(
                "MULTIPLE_CHOICE harus memiliki "
                "minimal dua jawaban benar."
            )

        if options and correct_count == len(options):
            errors.append(
                "Minimal satu pilihan harus salah."
            )

    return errors