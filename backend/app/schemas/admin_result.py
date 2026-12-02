import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any
from pydantic import BaseModel
from app.models.question import QuestionType
from app.models.quiz_attempt import AttemptStatus

class AdminAttemptSummary(BaseModel):
    attempt_id: uuid.UUID
    student_name: str
    student_grade: int
    status: AttemptStatus
    started_at: datetime
    expires_at: datetime
    submitted_at: datetime | None
    time_taken_seconds: int | None
    score: int
    maximum_score: int
    percentage: float
    passed: bool | None

class AdminQuizResultsResponse(BaseModel):
    quiz_id: uuid.UUID
    quiz_title: str
    grade: int
    total_attempts: int
    completed_attempts: int
    in_progress_attempts: int
    passed_attempts: int
    failed_attempts: int
    average_percentage: float
    highest_percentage: float
    lowest_percentage: float
    items: list[AdminAttemptSummary]

class AdminSelectedOptionResponse(BaseModel):
    option_id: uuid.UUID
    option_text: str | None
    image_url: str | None
    image_alt_text: str | None
    is_correct: bool

class AdminAttemptAnswerResponse(BaseModel):
    question_id: uuid.UUID
    display_order: int
    question_type: QuestionType
    question_text: str
    marks: int
    image_url: str | None
    image_alt_text: str | None
    selected_options: list[AdminSelectedOptionResponse]
    numeric_answer: Decimal | None
    text_answer: str | None
    structured_answer: Any | None
    is_correct: bool | None
    marks_awarded: int
    explanation: str | None

class AdminAttemptDetailResponse(BaseModel):
    attempt_id: uuid.UUID
    quiz_id: uuid.UUID
    quiz_title: str
    student_name: str
    student_grade: int
    status: AttemptStatus
    started_at: datetime
    expires_at: datetime
    submitted_at: datetime | None
    time_taken_seconds: int | None
    score: int
    maximum_score: int
    percentage: float
    passed: bool | None
    answers: list[AdminAttemptAnswerResponse]
