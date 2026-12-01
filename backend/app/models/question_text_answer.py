from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class QuestionTextAnswer(Base):
    __tablename__ = "question_text_answers"

    __table_args__ = (
        UniqueConstraint(
            "question_id",
            "normalized_answer",
            name="uq_question_text_answers_question_normalized",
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

    accepted_answer: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )

    normalized_answer: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )

    question: Mapped["Question"] = relationship(
        back_populates="accepted_text_answers",
    )