import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.quiz import QuizStatus


class QuizCreate(BaseModel):
    title: str = Field(
        min_length=3,
        max_length=150,
    )

    description: str | None = Field(
        default=None,
        max_length=1000,
    )

    grade: int = Field(
        ge=1,
        le=6,
    )

    duration_minutes: int = Field(
        ge=1,
        le=180,
    )

    passing_percentage: int = Field(
        default=60,
        ge=0,
        le=100,
    )


class QuizUpdate(BaseModel):
    title: str | None = Field(
        default=None,
        min_length=3,
        max_length=150,
    )

    description: str | None = Field(
        default=None,
        max_length=1000,
    )

    grade: int | None = Field(
        default=None,
        ge=1,
        le=6,
    )

    duration_minutes: int | None = Field(
        default=None,
        ge=1,
        le=180,
    )

    passing_percentage: int | None = Field(
        default=None,
        ge=0,
        le=100,
    )

    @model_validator(mode="after")
    def check_at_least_one_field(self) -> "QuizUpdate":
        if not self.model_fields_set:
            raise ValueError(
                "Minimal satu field harus diberikan."
            )

        return self


class QuizResponse(BaseModel):
    id: uuid.UUID
    title: str
    description: str | None
    grade: int
    duration_minutes: int
    passing_percentage: int
    quiz_code: str | None
    status: QuizStatus
    created_by: uuid.UUID
    published_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True,
    )


class QuizListResponse(BaseModel):
    items: list[QuizResponse]
    total: int
    page: int
    page_size: int