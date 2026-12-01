from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class AttemptStatus(str, enum.Enum):
    IN_PROGRESS = "IN_PROGRESS"
    SUBMITTED = "SUBMITTED"
    AUTO_SUBMITTED = "AUTO_SUBMITTED"


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    __table_args__ = (
        CheckConstraint(
            "student_grade >= 1 AND student_grade <= 6",
            name="ck_quiz_attempts_student_grade_1_to_6",
        ),
        CheckConstraint(
            "score >= 0",
            name="ck_quiz_attempts_score_non_negative",
        ),
        CheckConstraint(
            "maximum_score >= 0",
            name="ck_quiz_attempts_maximum_score_non_negative",
        ),
        CheckConstraint(
            "percentage >= 0 AND percentage <= 100",
            name="ck_quiz_attempts_percentage_0_to_100",
        ),
        CheckConstraint(
            "expires_at > started_at",
            name="ck_quiz_attempts_expiry_after_start",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    quiz_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "quizzes.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    student_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )

    student_grade: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    access_token_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        unique=True,
        index=True,
    )

    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    submitted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    score: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    maximum_score: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    percentage: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )

    passed: Mapped[bool | None] = mapped_column(
        nullable=True,
    )

    status: Mapped[AttemptStatus] = mapped_column(
        Enum(
            AttemptStatus,
            name="attempt_status",
            native_enum=False,
        ),
        default=AttemptStatus.IN_PROGRESS,
        nullable=False,
        index=True,
    )

    quiz: Mapped["Quiz"] = relationship(
        back_populates="attempts",
    )

    student_answers: Mapped[list["StudentAnswer"]] = relationship(
        back_populates="attempt",
        cascade="all, delete-orphan",
    )