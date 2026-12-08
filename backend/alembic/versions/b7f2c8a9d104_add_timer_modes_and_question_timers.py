"""add timer modes and question timers

Revision ID: b7f2c8a9d104
Revises: 9404a2cdfbc4
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "b7f2c8a9d104"
down_revision: Union[str, Sequence[str], None] = "9404a2cdfbc4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("quizzes", sa.Column("timer_mode", sa.Enum("OVERALL", "PER_QUESTION", name="timer_mode", native_enum=False), server_default="OVERALL", nullable=False))
    op.create_index(op.f("ix_quizzes_timer_mode"), "quizzes", ["timer_mode"], unique=False)
    op.add_column("questions", sa.Column("time_limit_seconds", sa.Integer(), nullable=True))
    op.create_check_constraint("ck_questions_time_limit_10_to_3600", "questions", "time_limit_seconds IS NULL OR (time_limit_seconds >= 10 AND time_limit_seconds <= 3600)")
    op.add_column("quiz_attempts", sa.Column("current_question_order", sa.Integer(), server_default="1", nullable=False))
    op.add_column("quiz_attempts", sa.Column("question_started_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("quiz_attempts", sa.Column("question_expires_at", sa.DateTime(timezone=True), nullable=True))
    op.create_check_constraint("ck_quiz_attempts_current_question_positive", "quiz_attempts", "current_question_order >= 1")
    op.alter_column("quizzes", "timer_mode", server_default=None)
    op.alter_column("quiz_attempts", "current_question_order", server_default=None)


def downgrade() -> None:
    op.drop_constraint("ck_quiz_attempts_current_question_positive", "quiz_attempts", type_="check")
    op.drop_column("quiz_attempts", "question_expires_at")
    op.drop_column("quiz_attempts", "question_started_at")
    op.drop_column("quiz_attempts", "current_question_order")
    op.drop_constraint("ck_questions_time_limit_10_to_3600", "questions", type_="check")
    op.drop_column("questions", "time_limit_seconds")
    op.drop_index(op.f("ix_quizzes_timer_mode"), table_name="quizzes")
    op.drop_column("quizzes", "timer_mode")
