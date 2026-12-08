import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator

from app.models.question import QuestionType

IMAGE_TYPES = {QuestionType.IMAGE_SINGLE_CHOICE, QuestionType.IMAGE_MULTIPLE_CHOICE}
OPTION_TYPES = {QuestionType.SINGLE_CHOICE, QuestionType.MULTIPLE_CHOICE, QuestionType.TRUE_FALSE, *IMAGE_TYPES}


def normalize_text(value: str) -> str:
    return " ".join(value.strip().casefold().split())


class AnswerOptionInput(BaseModel):
    option_text: str | None = Field(default=None, max_length=500)
    image_url: HttpUrl | None = None
    image_alt_text: str | None = Field(default=None, max_length=500)
    is_correct: bool = False


class NumericAnswerInput(BaseModel):
    correct_value: Decimal
    tolerance: Decimal = Field(default=Decimal("0"), ge=0)


class MatchingPairInput(BaseModel):
    left: str = Field(min_length=1, max_length=500)
    right: str = Field(min_length=1, max_length=500)


class AnswerOptionResponse(BaseModel):
    id: uuid.UUID
    option_text: str | None
    image_url: str | None
    image_alt_text: str | None
    is_correct: bool
    display_order: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class NumericAnswerResponse(BaseModel):
    correct_value: Decimal
    tolerance: Decimal
    model_config = ConfigDict(from_attributes=True)


class TextAnswerResponse(BaseModel):
    id: uuid.UUID
    accepted_answer: str
    model_config = ConfigDict(from_attributes=True)


class QuestionInput(BaseModel):
    question_type: QuestionType
    question_text: str = Field(min_length=3, max_length=2000)
    marks: int = Field(default=1, ge=1, le=100)
    time_limit_seconds: int | None = Field(default=None, ge=10, le=3600)
    explanation: str | None = Field(default=None, max_length=2000)
    image_url: HttpUrl | None = None
    image_alt_text: str | None = Field(default=None, max_length=500)
    is_required: bool = True
    options: list[AnswerOptionInput] | None = None
    numeric_answer: NumericAnswerInput | None = None
    accepted_text_answers: list[str] | None = Field(default=None, min_length=1, max_length=20)
    matching_pairs: list[MatchingPairInput] | None = Field(default=None, min_length=2, max_length=20)
    ordering_items: list[str] | None = Field(default=None, min_length=2, max_length=20)

    @model_validator(mode="after")
    def validate_configuration(self):
        if self.question_type not in IMAGE_TYPES and (self.image_url or self.image_alt_text):
            raise ValueError("Gambar hanya boleh digunakan pada soal berbasis gambar.")
        if self.question_type in OPTION_TYPES:
            self._validate_options()
        elif self.options is not None:
            raise ValueError("Pilihan hanya boleh digunakan pada soal pilihan.")
        if self.question_type == QuestionType.NUMERIC:
            if self.numeric_answer is None:
                raise ValueError("Jawaban numerik wajib diberikan.")
        elif self.numeric_answer is not None:
            raise ValueError("Jawaban numerik hanya untuk NUMERIC.")
        if self.question_type in {QuestionType.SHORT_TEXT, QuestionType.FILL_BLANK}:
            if not self.accepted_text_answers:
                raise ValueError("Minimal satu jawaban teks wajib diberikan.")
        elif self.accepted_text_answers is not None:
            raise ValueError("Jawaban teks hanya untuk SHORT_TEXT/FILL_BLANK.")
        if self.question_type == QuestionType.MATCHING:
            if not self.matching_pairs or len(self.matching_pairs) < 2:
                raise ValueError("Minimal dua pasangan wajib diberikan.")
        elif self.matching_pairs is not None:
            raise ValueError("Pasangan hanya untuk MATCHING.")
        if self.question_type == QuestionType.ORDERING:
            if not self.ordering_items or len(self.ordering_items) < 2:
                raise ValueError("Minimal dua item urutan wajib diberikan.")
        elif self.ordering_items is not None:
            raise ValueError("Item urutan hanya untuk ORDERING.")
        return self

    def _validate_options(self):
        if not self.options:
            raise ValueError("Pilihan jawaban wajib diberikan.")
        if self.question_type == QuestionType.TRUE_FALSE:
            if len(self.options) != 2:
                raise ValueError("TRUE_FALSE harus memiliki dua pilihan.")
        elif not 2 <= len(self.options) <= 6:
            raise ValueError("Soal pilihan harus memiliki 2-6 pilihan.")
        seen = set()
        for option in self.options:
            text = (option.option_text or "").strip()
            image = str(option.image_url) if option.image_url else ""
            if self.question_type in IMAGE_TYPES:
                if not text and not image:
                    raise ValueError("Setiap pilihan harus memiliki teks atau gambar.")
            else:
                if not text:
                    raise ValueError("Setiap pilihan wajib memiliki teks.")
                if image or option.image_alt_text:
                    raise ValueError("Gambar pilihan hanya untuk soal berbasis gambar.")
            key = (normalize_text(text), image)
            if key in seen:
                raise ValueError("Pilihan tidak boleh duplikat.")
            seen.add(key)
        correct = sum(x.is_correct for x in self.options)
        if self.question_type in {QuestionType.SINGLE_CHOICE, QuestionType.TRUE_FALSE, QuestionType.IMAGE_SINGLE_CHOICE} and correct != 1:
            raise ValueError("Harus ada tepat satu jawaban benar.")
        if self.question_type in {QuestionType.MULTIPLE_CHOICE, QuestionType.IMAGE_MULTIPLE_CHOICE}:
            if correct < 2:
                raise ValueError("Harus ada minimal dua jawaban benar.")
            if correct == len(self.options):
                raise ValueError("Minimal satu pilihan harus salah.")


class QuestionCreate(QuestionInput):
    pass


class QuestionUpdate(QuestionInput):
    pass


class QuestionResponse(BaseModel):
    id: uuid.UUID
    quiz_id: uuid.UUID
    question_type: QuestionType
    question_text: str
    marks: int
    display_order: int
    time_limit_seconds: int | None
    explanation: str | None
    image_url: str | None
    image_alt_text: str | None
    is_required: bool
    structured_config: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime
    answer_options: list[AnswerOptionResponse]
    numeric_answer: NumericAnswerResponse | None
    accepted_text_answers: list[TextAnswerResponse]
    model_config = ConfigDict(from_attributes=True)


class QuestionListResponse(BaseModel):
    items: list[QuestionResponse]
    total: int
