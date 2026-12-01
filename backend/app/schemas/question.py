import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    model_validator,
)

from app.models.question import QuestionType


class AnswerOptionInput(BaseModel):
    option_text: str = Field(
        min_length=1,
        max_length=500,
    )

    is_correct: bool = False


class NumericAnswerInput(BaseModel):
    correct_value: Decimal
    tolerance: Decimal = Field(
        default=Decimal("0"),
        ge=0,
    )


class MatchingPairInput(BaseModel):
    left: str = Field(
        min_length=1,
        max_length=500,
    )

    right: str = Field(
        min_length=1,
        max_length=500,
    )


class AnswerOptionResponse(BaseModel):
    id: uuid.UUID
    option_text: str
    is_correct: bool
    display_order: int
    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True,
    )


class NumericAnswerResponse(BaseModel):
    correct_value: Decimal
    tolerance: Decimal

    model_config = ConfigDict(
        from_attributes=True,
    )


class TextAnswerResponse(BaseModel):
    id: uuid.UUID
    accepted_answer: str

    model_config = ConfigDict(
        from_attributes=True,
    )


class QuestionBaseInput(BaseModel):
    question_type: QuestionType

    question_text: str = Field(
        min_length=3,
        max_length=2000,
    )

    marks: int = Field(
        default=1,
        ge=1,
        le=100,
    )

    explanation: str | None = Field(
        default=None,
        max_length=2000,
    )

    image_url: HttpUrl | None = None

    image_alt_text: str | None = Field(
        default=None,
        max_length=500,
    )

    is_required: bool = True

    options: list[AnswerOptionInput] | None = None
    numeric_answer: NumericAnswerInput | None = None

    accepted_text_answers: list[
        str
    ] | None = Field(
        default=None,
        min_length=1,
        max_length=20,
    )

    matching_pairs: list[
        MatchingPairInput
    ] | None = Field(
        default=None,
        min_length=2,
        max_length=20,
    )

    ordering_items: list[str] | None = Field(
        default=None,
        min_length=2,
        max_length=20,
    )

    @model_validator(mode="after")
    def validate_type_configuration(
        self,
    ) -> "QuestionBaseInput":
        option_types = {
            QuestionType.SINGLE_CHOICE,
            QuestionType.MULTIPLE_CHOICE,
            QuestionType.TRUE_FALSE,
        }

        text_types = {
            QuestionType.SHORT_TEXT,
            QuestionType.FILL_BLANK,
        }

        if self.image_url is not None and not self.image_alt_text:
            raise ValueError(
                "Deskripsi gambar wajib diisi jika gambar digunakan."
            )

        if self.question_type in option_types:
            self._validate_options()
        elif self.options is not None:
            raise ValueError(
                "Pilihan jawaban hanya boleh digunakan "
                "untuk pertanyaan pilihan."
            )

        if self.question_type == QuestionType.NUMERIC:
            if self.numeric_answer is None:
                raise ValueError(
                    "Jawaban numerik wajib diberikan."
                )
        elif self.numeric_answer is not None:
            raise ValueError(
                "Jawaban numerik hanya boleh digunakan "
                "untuk pertanyaan NUMERIC."
            )

        if self.question_type in text_types:
            self._validate_text_answers()
        elif self.accepted_text_answers is not None:
            raise ValueError(
                "Jawaban teks hanya boleh digunakan untuk "
                "SHORT_TEXT atau FILL_BLANK."
            )

        if self.question_type == QuestionType.MATCHING:
            self._validate_matching_pairs()
        elif self.matching_pairs is not None:
            raise ValueError(
                "Pasangan hanya boleh digunakan untuk MATCHING."
            )

        if self.question_type == QuestionType.ORDERING:
            self._validate_ordering_items()
        elif self.ordering_items is not None:
            raise ValueError(
                "Item urutan hanya boleh digunakan untuk ORDERING."
            )

        return self

    def _validate_options(self) -> None:
        if self.options is None:
            raise ValueError(
                "Pilihan jawaban wajib diberikan."
            )

        if self.question_type == QuestionType.TRUE_FALSE:
            if len(self.options) != 2:
                raise ValueError(
                    "TRUE_FALSE harus memiliki tepat dua pilihan."
                )
        elif not 2 <= len(self.options) <= 6:
            raise ValueError(
                "Pertanyaan pilihan harus memiliki 2 sampai 6 pilihan."
            )

        normalized = [
            option.option_text.strip().casefold()
            for option in self.options
        ]

        if any(not value for value in normalized):
            raise ValueError(
                "Pilihan jawaban tidak boleh kosong."
            )

        if len(normalized) != len(set(normalized)):
            raise ValueError(
                "Semua pilihan jawaban harus berbeda."
            )

        correct_count = sum(
            option.is_correct
            for option in self.options
        )

        if self.question_type in {
            QuestionType.SINGLE_CHOICE,
            QuestionType.TRUE_FALSE,
        } and correct_count != 1:
            raise ValueError(
                "Harus ada tepat satu jawaban benar."
            )

        if self.question_type == QuestionType.MULTIPLE_CHOICE:
            if correct_count < 2:
                raise ValueError(
                    "MULTIPLE_CHOICE harus memiliki "
                    "minimal dua jawaban benar."
                )

            if correct_count == len(self.options):
                raise ValueError(
                    "Minimal satu pilihan harus salah."
                )

    def _validate_text_answers(self) -> None:
        if not self.accepted_text_answers:
            raise ValueError(
                "Minimal satu jawaban teks harus diberikan."
            )

        normalized = [
            normalize_text(answer)
            for answer in self.accepted_text_answers
        ]

        if any(not answer for answer in normalized):
            raise ValueError(
                "Jawaban teks tidak boleh kosong."
            )

        if len(normalized) != len(set(normalized)):
            raise ValueError(
                "Jawaban teks yang sama tidak boleh diulang."
            )

    def _validate_matching_pairs(self) -> None:
        if not self.matching_pairs:
            raise ValueError(
                "Minimal dua pasangan harus diberikan."
            )

        left_values = [
            normalize_text(pair.left)
            for pair in self.matching_pairs
        ]

        right_values = [
            normalize_text(pair.right)
            for pair in self.matching_pairs
        ]

        if len(left_values) != len(set(left_values)):
            raise ValueError(
                "Bagian kiri pada pasangan harus berbeda."
            )

        if len(right_values) != len(set(right_values)):
            raise ValueError(
                "Bagian kanan pada pasangan harus berbeda."
            )

    def _validate_ordering_items(self) -> None:
        if not self.ordering_items:
            raise ValueError(
                "Minimal dua item urutan harus diberikan."
            )

        normalized = [
            normalize_text(item)
            for item in self.ordering_items
        ]

        if any(not item for item in normalized):
            raise ValueError(
                "Item urutan tidak boleh kosong."
            )

        if len(normalized) != len(set(normalized)):
            raise ValueError(
                "Item urutan harus berbeda."
            )


def normalize_text(value: str) -> str:
    return " ".join(
        value.strip().casefold().split()
    )


class QuestionCreate(QuestionBaseInput):
    pass


class QuestionUpdate(QuestionBaseInput):
    pass


class QuestionResponse(BaseModel):
    id: uuid.UUID
    quiz_id: uuid.UUID
    question_type: QuestionType
    question_text: str
    marks: int
    display_order: int
    explanation: str | None
    image_url: str | None
    image_alt_text: str | None
    is_required: bool
    structured_config: dict | None
    created_at: datetime
    updated_at: datetime

    answer_options: list[AnswerOptionResponse]
    numeric_answer: NumericAnswerResponse | None
    accepted_text_answers: list[TextAnswerResponse]

    model_config = ConfigDict(
        from_attributes=True,
    )


class QuestionListResponse(BaseModel):
    items: list[QuestionResponse]
    total: int