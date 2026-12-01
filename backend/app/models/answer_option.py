from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class AnswerOption(Base):
    __tablename__ = "answer_options"

    __table_args__ = (
        CheckConstraint(
            "display_order >= 1 AND display_order <= 6",
            name="ck_answer_options_display_order_1_to_6",
        ),
        UniqueConstraint(
            "question_id",
            "display_order",
            name="uq_answer_options_question_display_order",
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
        nullable=False,
        index=True,
    )

    option_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    is_correct: Mapped[bool] = mapped_column(
        default=False,
        nullable=False,
    )

    display_order: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    question: Mapped["Question"] = relationship(
        back_populates="answer_options",
    )

    student_answer_selections: Mapped[
        list["StudentAnswerSelection"]
    ] = relationship(
        back_populates="answer_option",
    )
