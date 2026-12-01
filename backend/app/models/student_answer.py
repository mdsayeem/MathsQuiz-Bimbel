from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class StudentAnswer(Base):
    __tablename__ = "student_answers"

    __table_args__ = (
        UniqueConstraint(
            "attempt_id",
            "question_id",
            name="uq_student_answers_attempt_question",
        ),
        CheckConstraint(
            "marks_awarded >= 0",
            name="ck_student_answers_marks_non_negative",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    attempt_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "quiz_attempts.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    question_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "questions.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    numeric_answer: Mapped[Decimal | None] = mapped_column(
        Numeric(20, 6),
        nullable=True,
    )

    text_answer: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    structured_answer: Mapped[dict[str, Any] | list[Any] | None] = (
        mapped_column(
            JSON,
            nullable=True,
        )
    )

    is_correct: Mapped[bool | None] = mapped_column(
        nullable=True,
    )

    marks_awarded: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    answered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    attempt: Mapped["QuizAttempt"] = relationship(
        back_populates="student_answers",
    )

    question: Mapped["Question"] = relationship(
        back_populates="student_answers",
    )

    selections: Mapped[list["StudentAnswerSelection"]] = relationship(
        back_populates="student_answer",
        cascade="all, delete-orphan",
    )