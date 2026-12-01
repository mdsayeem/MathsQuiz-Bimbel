from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class StudentAnswerSelection(Base):
    __tablename__ = "student_answer_selections"

    __table_args__ = (
        UniqueConstraint(
            "student_answer_id",
            "answer_option_id",
            name="uq_student_answer_selection_option",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    student_answer_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "student_answers.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    answer_option_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "answer_options.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    student_answer: Mapped["StudentAnswer"] = relationship(
        back_populates="selections",
    )

    answer_option: Mapped["AnswerOption"] = relationship(
        back_populates="student_answer_selections",
    )