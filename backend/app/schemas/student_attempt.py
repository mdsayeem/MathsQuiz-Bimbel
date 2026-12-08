import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field, model_validator

from app.models.question import QuestionType
from app.models.quiz import TimerMode
from app.models.quiz_attempt import AttemptStatus


class StartAttemptRequest(BaseModel):
    student_name: str = Field(min_length=2, max_length=100)
    student_grade: int = Field(ge=1, le=6)


class StartAttemptResponse(BaseModel):
    attempt_id: uuid.UUID
    attempt_token: str
    student_name: str
    quiz_title: str
    grade: int
    duration_minutes: int
    timer_mode: TimerMode
    total_questions: int
    current_question_order: int
    started_at: datetime
    expires_at: datetime
    question_started_at: datetime | None
    question_expires_at: datetime | None
    server_time: datetime
    status: AttemptStatus


class StudentOptionResponse(BaseModel):
    id: uuid.UUID
    option_text: str | None
    image_url: str | None
    image_alt_text: str | None
    display_order: int


class MatchingItemResponse(BaseModel):
    id: str
    text: str


class StudentQuestionResponse(BaseModel):
    id: uuid.UUID
    question_type: QuestionType
    question_text: str
    marks: int
    display_order: int
    time_limit_seconds: int | None
    image_url: str | None
    image_alt_text: str | None
    is_required: bool
    answer_options: list[StudentOptionResponse]
    matching_left_items: list[MatchingItemResponse]
    matching_right_items: list[MatchingItemResponse]
    ordering_items: list[str]
    selected_option_ids: list[uuid.UUID]
    numeric_answer: Decimal | None
    text_answer: str | None
    structured_answer: Any | None


class AttemptResponse(BaseModel):
    attempt_id: uuid.UUID
    quiz_id: uuid.UUID
    quiz_title: str
    student_name: str
    student_grade: int
    timer_mode: TimerMode
    total_questions: int
    current_question_order: int
    started_at: datetime
    expires_at: datetime
    question_started_at: datetime | None
    question_expires_at: datetime | None
    server_time: datetime
    status: AttemptStatus
    questions: list[StudentQuestionResponse]


class SaveAnswerRequest(BaseModel):
    selected_option_ids: list[uuid.UUID] | None = None
    numeric_answer: Decimal | None = None
    text_answer: str | None = Field(default=None, max_length=1000)
    structured_answer: Any | None = None

    @model_validator(mode="after")
    def one_format(self):
        if sum(x is not None for x in [self.selected_option_ids, self.numeric_answer, self.text_answer, self.structured_answer]) != 1:
            raise ValueError("Berikan tepat satu jenis jawaban.")
        return self


class SaveAnswerResponse(BaseModel):
    question_id: uuid.UUID
    saved: bool
    saved_at: datetime


class AdvanceQuestionResponse(BaseModel):
    completed: bool
    status: AttemptStatus
    current_question_order: int
    question_started_at: datetime | None
    question_expires_at: datetime | None
    server_time: datetime
    question: StudentQuestionResponse | None


class SubmitAttemptResponse(BaseModel):
    attempt_id: uuid.UUID
    status: AttemptStatus
    submitted_at: datetime
    score: int
    maximum_score: int
    percentage: float
    passed: bool


class ResultQuestionResponse(BaseModel):
    question_id: uuid.UUID
    display_order: int
    question_text: str
    question_type: QuestionType
    marks: int
    marks_awarded: int
    is_correct: bool
    explanation: str | None


class AttemptResultResponse(BaseModel):
    attempt_id: uuid.UUID
    quiz_title: str
    student_name: str
    status: AttemptStatus
    submitted_at: datetime
    score: int
    maximum_score: int
    percentage: float
    passed: bool
    questions: list[ResultQuestionResponse]
