import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import (
    Session,
    joinedload,
    selectinload,
)

from app.models.answer_option import AnswerOption
from app.models.question import Question, QuestionType
from app.models.question_numeric_answer import QuestionNumericAnswer
from app.models.question_text_answer import QuestionTextAnswer
from app.models.quiz import QuizStatus
from app.models.user import User
from app.schemas.question import (
    QuestionCreate,
    QuestionUpdate,
    normalize_text,
)
from app.services.quiz_service import get_owned_quiz


def question_load_options():
    return (
        joinedload(Question.quiz),
        selectinload(Question.answer_options),
        joinedload(Question.numeric_answer),
        selectinload(Question.accepted_text_answers),
    )


def get_owned_question(
    database: Session,
    question_id: uuid.UUID,
    admin: User,
):
    question = database.scalar(
        select(Question)
        .options(*question_load_options())
        .where(
            Question.id == question_id,
            Question.quiz.has(
                created_by=admin.id,
            ),
        )
    )

    if question is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pertanyaan tidak ditemukan.",
        )

    return question


def create_question(
    database: Session,
    quiz_id: uuid.UUID,
    question_data: QuestionCreate,
    admin: User,
):
    quiz = get_owned_quiz(
        database=database,
        quiz_id=quiz_id,
        admin=admin,
    )

    ensure_draft_quiz(quiz.status)

    question_count = database.scalar(
        select(func.count(Question.id)).where(
            Question.quiz_id == quiz.id,
        )
    ) or 0

    if question_count >= 100:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Satu kuis maksimal memiliki "
                "100 pertanyaan."
            ),
        )

    question = Question(
        quiz_id=quiz.id,
        display_order=question_count + 1,
    )

    apply_question_configuration(
        question=question,
        question_data=question_data,
    )

    database.add(question)
    database.commit()

    return get_owned_question(
        database=database,
        question_id=question.id,
        admin=admin,
    )


def list_questions(
    database: Session,
    quiz_id: uuid.UUID,
    admin: User,
):
    quiz = get_owned_quiz(
        database=database,
        quiz_id=quiz_id,
        admin=admin,
    )

    result = database.scalars(
        select(Question)
        .options(*question_load_options())
        .where(
            Question.quiz_id == quiz.id,
        )
        .order_by(
            Question.display_order.asc(),
        )
    )

    return list(
        result.unique().all()
    )


def update_question(
    database: Session,
    question: Question,
    question_data: QuestionUpdate,
    admin: User,
):
    ensure_draft_quiz(question.quiz.status)

    question_id = question.id

    clear_answer_configuration(
        database=database,
        question=question,
    )

    apply_question_configuration(
        question=question,
        question_data=question_data,
    )

    database.commit()

    return get_owned_question(
        database=database,
        question_id=question_id,
        admin=admin,
    )


def delete_question(
    database: Session,
    question: Question,
):
    ensure_draft_quiz(question.quiz.status)

    quiz_id = question.quiz_id
    deleted_order = question.display_order

    database.delete(question)
    database.flush()

    later_questions = list(
        database.scalars(
            select(Question)
            .where(
                Question.quiz_id == quiz_id,
                Question.display_order > deleted_order,
            )
            .order_by(
                Question.display_order.asc(),
            )
        ).all()
    )

    for later_question in later_questions:
        later_question.display_order -= 1

    database.commit()


def ensure_draft_quiz(
    quiz_status: QuizStatus,
):
    if quiz_status != QuizStatus.DRAFT:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Pertanyaan hanya dapat diubah "
                "pada kuis berstatus DRAFT."
            ),
        )


def clear_answer_configuration(
    database: Session,
    question: Question,
):
    question.answer_options.clear()
    question.accepted_text_answers.clear()
    question.numeric_answer = None
    question.structured_config = None

    database.flush()


def apply_question_configuration(
    question: Question,
    question_data: QuestionCreate | QuestionUpdate,
):
    question.question_type = question_data.question_type
    question.question_text = question_data.question_text.strip()
    question.marks = question_data.marks

    question.explanation = clean_optional_text(
        question_data.explanation,
    )

    question.image_url = (
        str(question_data.image_url)
        if question_data.image_url is not None
        else None
    )

    question.image_alt_text = clean_optional_text(
        question_data.image_alt_text,
    )

    question.is_required = question_data.is_required

    configure_answer_options(
        question=question,
        question_data=question_data,
    )

    configure_numeric_answer(
        question=question,
        question_data=question_data,
    )

    configure_text_answers(
        question=question,
        question_data=question_data,
    )

    configure_structured_answer(
        question=question,
        question_data=question_data,
    )


def configure_answer_options(
    question: Question,
    question_data: QuestionCreate | QuestionUpdate,
):
    if not question_data.options:
        return

    for position, option_data in enumerate(
        question_data.options,
        start=1,
    ):
        question.answer_options.append(
            AnswerOption(
                option_text=option_data.option_text.strip(),
                is_correct=option_data.is_correct,
                display_order=position,
            )
        )


def configure_numeric_answer(
    question: Question,
    question_data: QuestionCreate | QuestionUpdate,
):
    if question_data.numeric_answer is None:
        return

    question.numeric_answer = QuestionNumericAnswer(
        correct_value=(
            question_data.numeric_answer.correct_value
        ),
        tolerance=(
            question_data.numeric_answer.tolerance
        ),
    )


def configure_text_answers(
    question: Question,
    question_data: QuestionCreate | QuestionUpdate,
):
    if not question_data.accepted_text_answers:
        return

    for accepted_answer in question_data.accepted_text_answers:
        question.accepted_text_answers.append(
            QuestionTextAnswer(
                accepted_answer=accepted_answer.strip(),
                normalized_answer=normalize_text(
                    accepted_answer,
                ),
            )
        )


def configure_structured_answer(
    question: Question,
    question_data: QuestionCreate | QuestionUpdate,
):
    if question_data.question_type == QuestionType.MATCHING:
        question.structured_config = {
            "pairs": [
                {
                    "left": pair.left.strip(),
                    "right": pair.right.strip(),
                }
                for pair in (
                    question_data.matching_pairs or []
                )
            ]
        }

        return

    if question_data.question_type == QuestionType.ORDERING:
        question.structured_config = {
            "correct_order": [
                item.strip()
                for item in (
                    question_data.ordering_items or []
                )
            ]
        }

        return

    question.structured_config = None


def clean_optional_text(
    value: str | None,
):
    if value is None:
        return None

    cleaned_value = value.strip()

    return cleaned_value or None