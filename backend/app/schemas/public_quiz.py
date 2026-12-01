import uuid

from pydantic import BaseModel

from app.models.question import QuestionType


class PublicAnswerOptionResponse(BaseModel):
    id: uuid.UUID
    option_text: str
    display_order: int


class PublicMatchingItemResponse(BaseModel):
    id: str
    text: str


class PublicQuestionResponse(BaseModel):
    id: uuid.UUID
    question_type: QuestionType
    question_text: str
    marks: int
    display_order: int
    image_url: str | None
    image_alt_text: str | None
    is_required: bool

    answer_options: list[PublicAnswerOptionResponse]
    matching_left_items: list[PublicMatchingItemResponse]
    matching_right_items: list[PublicMatchingItemResponse]
    ordering_items: list[str]


class PublicQuizLookupResponse(BaseModel):
    id: uuid.UUID
    title: str
    description: str | None
    grade: int
    duration_minutes: int
    passing_percentage: int
    quiz_code: str
    question_count: int
    total_marks: int