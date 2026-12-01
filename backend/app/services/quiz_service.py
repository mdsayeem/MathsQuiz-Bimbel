import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.quiz import Quiz, QuizStatus
from app.models.user import User
from app.schemas.quiz import QuizCreate, QuizUpdate


def normalize_optional_text(
    value: str | None,
) -> str | None:
    if value is None:
        return None

    normalized_value = value.strip()

    if not normalized_value:
        return None

    return normalized_value


def create_quiz(
    database: Session,
    quiz_data: QuizCreate,
    admin: User,
) -> Quiz:
    quiz = Quiz(
        title=quiz_data.title.strip(),
        description=normalize_optional_text(
            quiz_data.description,
        ),
        grade=quiz_data.grade,
        duration_minutes=quiz_data.duration_minutes,
        passing_percentage=quiz_data.passing_percentage,
        status=QuizStatus.DRAFT,
        created_by=admin.id,
    )

    database.add(quiz)
    database.commit()
    database.refresh(quiz)

    return quiz


def list_quizzes(
    database: Session,
    admin: User,
    page: int,
    page_size: int,
    quiz_status: QuizStatus | None = None,
    grade: int | None = None,
) -> tuple[list[Quiz], int]:
    filters = [
        Quiz.created_by == admin.id,
    ]

    if quiz_status is not None:
        filters.append(
            Quiz.status == quiz_status,
        )

    if grade is not None:
        filters.append(
            Quiz.grade == grade,
        )

    total = database.scalar(
        select(func.count(Quiz.id)).where(
            *filters,
        )
    ) or 0

    quizzes = list(
        database.scalars(
            select(Quiz)
            .where(*filters)
            .order_by(
                Quiz.created_at.desc(),
            )
            .offset(
                (page - 1) * page_size,
            )
            .limit(page_size)
        ).all()
    )

    return quizzes, total


def get_owned_quiz(
    database: Session,
    quiz_id: uuid.UUID,
    admin: User,
) -> Quiz:
    quiz = database.scalar(
        select(Quiz).where(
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


def update_quiz(
    database: Session,
    quiz: Quiz,
    quiz_data: QuizUpdate,
) -> Quiz:
    if quiz.status != QuizStatus.DRAFT:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Hanya kuis berstatus DRAFT "
                "yang dapat diubah."
            ),
        )

    update_data = quiz_data.model_dump(
        exclude_unset=True,
    )

    if "title" in update_data:
        update_data["title"] = (
            update_data["title"].strip()
        )

    if "description" in update_data:
        update_data["description"] = (
            normalize_optional_text(
                update_data["description"],
            )
        )

    for field_name, value in (
        update_data.items()
    ):
        setattr(
            quiz,
            field_name,
            value,
        )

    database.commit()
    database.refresh(quiz)

    return quiz


def delete_quiz(
    database: Session,
    quiz: Quiz,
) -> None:
    """
    Delete a quiz regardless of its status.

    Related questions, attempts, answers,
    and selections are deleted through
    configured cascade relationships and
    foreign-key cascade rules.
    """

    database.delete(quiz)

    try:
        database.commit()
    except Exception:
        database.rollback()

        raise HTTPException(
            status_code=(
                status.HTTP_409_CONFLICT
            ),
            detail=(
                "Kuis tidak dapat dihapus "
                "karena masih memiliki data "
                "terkait yang dilindungi."
            ),
        )