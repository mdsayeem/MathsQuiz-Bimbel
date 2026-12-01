import hashlib
import hmac
import random
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import (
    Session,
    joinedload,
    selectinload,
)

from app.models.answer_option import AnswerOption
from app.models.question import Question, QuestionType
from app.models.quiz import Quiz, QuizStatus
from app.models.quiz_attempt import AttemptStatus, QuizAttempt
from app.models.student_answer import StudentAnswer
from app.models.student_answer_selection import StudentAnswerSelection
from app.schemas.question import normalize_text
from app.schemas.student_attempt import (
    SaveAnswerRequest,
    StartAttemptRequest,
)


def utc_now():
    return datetime.now(timezone.utc)


def hash_attempt_token(token):
    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


def create_attempt_token():
    return secrets.token_urlsafe(48)


def load_published_quiz(
    database,
    quiz_id,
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
            Quiz.status == QuizStatus.PUBLISHED,
        )
    )

    if quiz is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                "Kuis tidak ditemukan atau sudah ditutup."
            ),
        )

    if not quiz.questions:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Kuis belum memiliki pertanyaan.",
        )

    return quiz


def start_attempt(
    database: Session,
    quiz_id: uuid.UUID,
    attempt_data: StartAttemptRequest,
):
    quiz = load_published_quiz(
        database=database,
        quiz_id=quiz_id,
    )

    if attempt_data.student_grade != quiz.grade:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Kuis ini dibuat untuk Kelas {quiz.grade}."
            ),
        )

    now = utc_now()
    raw_token = create_attempt_token()

    attempt = QuizAttempt(
        quiz_id=quiz.id,
        student_name=attempt_data.student_name.strip(),
        student_grade=attempt_data.student_grade,
        access_token_hash=hash_attempt_token(raw_token),
        started_at=now,
        expires_at=now + timedelta(
            minutes=quiz.duration_minutes
        ),
        status=AttemptStatus.IN_PROGRESS,
        score=0,
        maximum_score=0,
        percentage=0,
    )

    database.add(attempt)
    database.commit()
    database.refresh(attempt)

    return attempt, raw_token, quiz


def load_attempt(
    database: Session,
    attempt_id: uuid.UUID,
    raw_token: str,
):
    attempt = database.scalar(
        select(QuizAttempt)
        .options(
            joinedload(QuizAttempt.quiz),
            selectinload(
                QuizAttempt.student_answers
            ).selectinload(
                StudentAnswer.selections
            ),
        )
        .where(
            QuizAttempt.id == attempt_id,
        )
    )

    if attempt is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Percobaan kuis tidak ditemukan.",
        )

    supplied_hash = hash_attempt_token(raw_token)

    if not hmac.compare_digest(
        attempt.access_token_hash,
        supplied_hash,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token percobaan tidak valid.",
        )

    finalize_if_expired(
        database=database,
        attempt=attempt,
    )

    return attempt


def load_attempt_questions(
    database: Session,
    attempt: QuizAttempt,
):
    return list(
        database.scalars(
            select(Question)
            .options(
                selectinload(Question.answer_options),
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


def get_existing_answer(
    database: Session,
    attempt_id: uuid.UUID,
    question_id: uuid.UUID,
):
    return database.scalar(
        select(StudentAnswer)
        .options(
            selectinload(StudentAnswer.selections)
        )
        .where(
            StudentAnswer.attempt_id == attempt_id,
            StudentAnswer.question_id == question_id,
        )
    )


def save_answer(
    database: Session,
    attempt: QuizAttempt,
    question_id: uuid.UUID,
    answer_data: SaveAnswerRequest,
):
    ensure_attempt_active(attempt)

    question = database.scalar(
        select(Question)
        .options(
            selectinload(Question.answer_options)
        )
        .where(
            Question.id == question_id,
            Question.quiz_id == attempt.quiz_id,
        )
    )

    if question is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pertanyaan tidak ditemukan.",
        )

    validate_answer_format(
        question=question,
        answer_data=answer_data,
    )

    answer = get_existing_answer(
        database=database,
        attempt_id=attempt.id,
        question_id=question.id,
    )

    if answer is None:
        answer = StudentAnswer(
            attempt_id=attempt.id,
            question_id=question.id,
        )

        database.add(answer)
        database.flush()

    answer.numeric_answer = None
    answer.text_answer = None
    answer.structured_answer = None
    answer.is_correct = None
    answer.marks_awarded = 0

    answer.selections.clear()
    database.flush()

    if answer_data.selected_option_ids is not None:
        save_option_selections(
            database=database,
            answer=answer,
            question=question,
            selected_option_ids=(
                answer_data.selected_option_ids
            ),
        )

    elif answer_data.numeric_answer is not None:
        answer.numeric_answer = (
            answer_data.numeric_answer
        )

    elif answer_data.text_answer is not None:
        answer.text_answer = (
            answer_data.text_answer.strip()
        )

    else:
        answer.structured_answer = (
            answer_data.structured_answer
        )

    answer.answered_at = utc_now()

    database.commit()
    database.refresh(answer)

    return answer


def validate_answer_format(
    question: Question,
    answer_data: SaveAnswerRequest,
):
    option_types = {
        QuestionType.SINGLE_CHOICE,
        QuestionType.MULTIPLE_CHOICE,
        QuestionType.TRUE_FALSE,
    }

    text_types = {
        QuestionType.SHORT_TEXT,
        QuestionType.FILL_BLANK,
    }

    if question.question_type in option_types:
        if answer_data.selected_option_ids is None:
            raise invalid_answer_type()

        selected_count = len(
            set(answer_data.selected_option_ids)
        )

        if question.question_type in {
            QuestionType.SINGLE_CHOICE,
            QuestionType.TRUE_FALSE,
        } and selected_count != 1:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Pilih tepat satu jawaban.",
            )

        if (
            question.question_type
            == QuestionType.MULTIPLE_CHOICE
            and selected_count < 1
        ):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Pilih minimal satu jawaban.",
            )

        return

    if question.question_type == QuestionType.NUMERIC:
        if answer_data.numeric_answer is None:
            raise invalid_answer_type()

        return

    if question.question_type in text_types:
        if answer_data.text_answer is None:
            raise invalid_answer_type()

        if not answer_data.text_answer.strip():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Jawaban tidak boleh kosong.",
            )

        return

    if question.question_type in {
        QuestionType.MATCHING,
        QuestionType.ORDERING,
    }:
        if answer_data.structured_answer is None:
            raise invalid_answer_type()

        return

    raise invalid_answer_type()


def invalid_answer_type():
    return HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        detail=(
            "Format jawaban tidak sesuai "
            "dengan jenis pertanyaan."
        ),
    )


def save_option_selections(
    database: Session,
    answer: StudentAnswer,
    question: Question,
    selected_option_ids,
):
    unique_ids = set(selected_option_ids)

    option_ids = {
        option.id
        for option in question.answer_options
    }

    if not unique_ids.issubset(option_ids):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "Salah satu pilihan jawaban "
                "tidak valid."
            ),
        )

    for option_id in unique_ids:
        answer.selections.append(
            StudentAnswerSelection(
                answer_option_id=option_id,
            )
        )


def ensure_attempt_active(
    attempt: QuizAttempt,
):
    if attempt.status != AttemptStatus.IN_PROGRESS:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Kuis sudah dikumpulkan.",
        )

    if utc_now() >= attempt.expires_at:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Waktu kuis telah habis.",
        )


def finalize_if_expired(
    database: Session,
    attempt: QuizAttempt,
):
    if (
        attempt.status == AttemptStatus.IN_PROGRESS
        and utc_now() >= attempt.expires_at
    ):
        score_attempt(
            database=database,
            attempt=attempt,
            final_status=AttemptStatus.AUTO_SUBMITTED,
        )


def submit_attempt(
    database: Session,
    attempt: QuizAttempt,
):
    if attempt.status != AttemptStatus.IN_PROGRESS:
        return attempt

    final_status = AttemptStatus.SUBMITTED

    if utc_now() >= attempt.expires_at:
        final_status = AttemptStatus.AUTO_SUBMITTED

    score_attempt(
        database=database,
        attempt=attempt,
        final_status=final_status,
    )

    return attempt


def score_attempt(
    database: Session,
    attempt: QuizAttempt,
    final_status: AttemptStatus,
):
    questions = list(
        database.scalars(
            select(Question)
            .options(
                selectinload(Question.answer_options),
                joinedload(Question.numeric_answer),
                selectinload(
                    Question.accepted_text_answers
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
            select(StudentAnswer)
            .options(
                selectinload(StudentAnswer.selections)
            )
            .where(
                StudentAnswer.attempt_id == attempt.id,
            )
        )
        .unique()
        .all()
    )

    answers_by_question = {
        answer.question_id: answer
        for answer in answers
    }

    total_score = 0
    maximum_score = sum(
        question.marks
        for question in questions
    )

    for question in questions:
        answer = answers_by_question.get(question.id)

        if answer is None:
            continue

        is_correct = evaluate_answer(
            question=question,
            answer=answer,
        )

        answer.is_correct = is_correct
        answer.marks_awarded = (
            question.marks if is_correct else 0
        )

        total_score += answer.marks_awarded

    percentage = (
        round(
            total_score * 100 / maximum_score,
            2,
        )
        if maximum_score > 0
        else 0
    )

    attempt.score = total_score
    attempt.maximum_score = maximum_score
    attempt.percentage = percentage
    attempt.passed = (
        percentage >= attempt.quiz.passing_percentage
    )
    attempt.status = final_status
    attempt.submitted_at = utc_now()

    database.commit()
    database.refresh(attempt)


def evaluate_answer(
    question: Question,
    answer: StudentAnswer,
):
    if question.question_type in {
        QuestionType.SINGLE_CHOICE,
        QuestionType.MULTIPLE_CHOICE,
        QuestionType.TRUE_FALSE,
    }:
        selected_ids = {
            selection.answer_option_id
            for selection in answer.selections
        }

        correct_ids = {
            option.id
            for option in question.answer_options
            if option.is_correct
        }

        return (
            bool(selected_ids)
            and selected_ids == correct_ids
        )

    if question.question_type == QuestionType.NUMERIC:
        if (
            answer.numeric_answer is None
            or question.numeric_answer is None
        ):
            return False

        difference = abs(
            Decimal(answer.numeric_answer)
            - Decimal(
                question.numeric_answer.correct_value
            )
        )

        return difference <= Decimal(
            question.numeric_answer.tolerance
        )

    if question.question_type in {
        QuestionType.SHORT_TEXT,
        QuestionType.FILL_BLANK,
    }:
        if not answer.text_answer:
            return False

        normalized_student_answer = normalize_text(
            answer.text_answer
        )

        accepted_answers = {
            accepted.normalized_answer
            for accepted in (
                question.accepted_text_answers
            )
        }

        return (
            normalized_student_answer
            in accepted_answers
        )

    if question.question_type == QuestionType.MATCHING:
        return evaluate_matching(
            question=question,
            answer=answer,
        )

    if question.question_type == QuestionType.ORDERING:
        expected = (
            question.structured_config or {}
        ).get("correct_order", [])

        submitted = answer.structured_answer

        return (
            isinstance(submitted, list)
            and submitted == expected
        )

    return False


def evaluate_matching(
    question: Question,
    answer: StudentAnswer,
):
    expected_pairs = (
        question.structured_config or {}
    ).get("pairs", [])

    submitted_pairs = answer.structured_answer

    if not isinstance(submitted_pairs, list):
        return False

    expected = {
        (
            normalize_text(pair["left"]),
            normalize_text(pair["right"]),
        )
        for pair in expected_pairs
    }

    try:
        submitted = {
            (
                normalize_text(pair["left"]),
                normalize_text(pair["right"]),
            )
            for pair in submitted_pairs
        }
    except (
        KeyError,
        TypeError,
        AttributeError,
    ):
        return False

    return submitted == expected


def build_safe_question(
    question: Question,
    saved_answer: StudentAnswer | None,
):
    options = [
        {
            "id": option.id,
            "option_text": option.option_text,
            "display_order": option.display_order,
        }
        for option in question.answer_options
    ]

    matching_left_items = []
    matching_right_items = []
    ordering_items = []

    if question.question_type == QuestionType.MATCHING:
        pairs = (
            question.structured_config or {}
        ).get("pairs", [])

        matching_left_items = [
            {
                "id": f"left-{index}",
                "text": pair["left"],
            }
            for index, pair in enumerate(
                pairs,
                start=1,
            )
        ]

        matching_right_items = [
            {
                "id": f"right-{index}",
                "text": pair["right"],
            }
            for index, pair in enumerate(
                pairs,
                start=1,
            )
        ]

        random.shuffle(matching_right_items)

    if question.question_type == QuestionType.ORDERING:
        ordering_items = list(
            (
                question.structured_config or {}
            ).get("correct_order", [])
        )

        random.shuffle(ordering_items)

    selected_option_ids = []

    if saved_answer is not None:
        selected_option_ids = [
            selection.answer_option_id
            for selection in saved_answer.selections
        ]

    return {
        "id": question.id,
        "question_type": question.question_type,
        "question_text": question.question_text,
        "marks": question.marks,
        "display_order": question.display_order,
        "image_url": question.image_url,
        "image_alt_text": question.image_alt_text,
        "is_required": question.is_required,
        "answer_options": options,
        "matching_left_items": matching_left_items,
        "matching_right_items": matching_right_items,
        "ordering_items": ordering_items,
        "selected_option_ids": selected_option_ids,
        "numeric_answer": (
            saved_answer.numeric_answer
            if saved_answer
            else None
        ),
        "text_answer": (
            saved_answer.text_answer
            if saved_answer
            else None
        ),
        "structured_answer": (
            saved_answer.structured_answer
            if saved_answer
            else None
        ),
    }