from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class QuestionNumericAnswer(Base):
    __tablename__ = "question_numeric_answers"

    __table_args__ = (
        CheckConstraint(
            "tolerance >= 0",
            name="ck_question_numeric_answers_tolerance_non_negative",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    question_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "questions.id",
            ondelete="CASCADE",
        ),
        unique=True,
        nullable=False,
        index=True,
    )

    correct_value: Mapped[Decimal] = mapped_column(
        Numeric(20, 6),
        nullable=False,
    )

    tolerance: Mapped[Decimal] = mapped_column(
        Numeric(20, 6),
        default=Decimal("0"),
        nullable=False,
    )

    question: Mapped["Question"] = relationship(
        back_populates="numeric_answer",
    )