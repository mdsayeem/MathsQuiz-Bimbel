import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.answer_option import AnswerOption
from app.models.question import Question, QuestionType
from app.models.question_numeric_answer import QuestionNumericAnswer
from app.models.question_text_answer import QuestionTextAnswer
from app.models.quiz import QuizStatus
from app.models.user import User
from app.schemas.question import QuestionCreate, QuestionUpdate, normalize_text
from app.services.quiz_service import get_owned_quiz


def question_load_options():
    return (
        joinedload(Question.quiz),
        selectinload(Question.answer_options),
        joinedload(Question.numeric_answer),
        selectinload(Question.accepted_text_answers),
    )


def get_owned_question(database: Session, question_id: uuid.UUID, admin: User):
    question = database.scalar(select(Question).options(*question_load_options()).where(
        Question.id == question_id,
        Question.quiz.has(created_by=admin.id),
    ))
    if question is None:
        raise HTTPException(status_code=404, detail="Pertanyaan tidak ditemukan.")
    return question


def ensure_draft(status_value):
    if status_value != QuizStatus.DRAFT:
        raise HTTPException(status_code=409, detail="Pertanyaan hanya dapat diubah pada kuis DRAFT.")


def create_question(database: Session, quiz_id: uuid.UUID, question_data: QuestionCreate, admin: User):
    quiz = get_owned_quiz(database, quiz_id, admin)
    ensure_draft(quiz.status)
    count = database.scalar(select(func.count(Question.id)).where(Question.quiz_id == quiz.id)) or 0
    if count >= 100:
        raise HTTPException(status_code=409, detail="Satu kuis maksimal memiliki 100 pertanyaan.")
    question = Question(quiz_id=quiz.id, display_order=count + 1)
    apply_configuration(question, question_data)
    database.add(question)
    database.commit()
    return get_owned_question(database, question.id, admin)


def list_questions(database: Session, quiz_id: uuid.UUID, admin: User):
    quiz = get_owned_quiz(database, quiz_id, admin)
    result = database.scalars(select(Question).options(*question_load_options()).where(Question.quiz_id == quiz.id).order_by(Question.display_order))
    return list(result.unique().all())


def update_question(database: Session, question: Question, question_data: QuestionUpdate, admin: User):
    ensure_draft(question.quiz.status)
    question_id = question.id
    question.answer_options.clear()
    question.accepted_text_answers.clear()
    question.numeric_answer = None
    question.structured_config = None
    database.flush()
    apply_configuration(question, question_data)
    database.commit()
    return get_owned_question(database, question_id, admin)


def delete_question(database: Session, question: Question):
    ensure_draft(question.quiz.status)
    quiz_id, removed_order = question.quiz_id, question.display_order
    database.delete(question)
    database.flush()
    later = database.scalars(select(Question).where(Question.quiz_id == quiz_id, Question.display_order > removed_order).order_by(Question.display_order)).all()
    for item in later:
        item.display_order -= 1
    database.commit()


def apply_configuration(question, data):
    question.question_type = data.question_type
    question.question_text = data.question_text.strip()
    question.marks = data.marks
    question.explanation = clean(data.explanation)
    question.image_url = str(data.image_url) if data.image_url else None
    question.image_alt_text = clean(data.image_alt_text)
    question.is_required = data.is_required

    for position, option in enumerate(data.options or [], 1):
        question.answer_options.append(AnswerOption(
            option_text=clean(option.option_text),
            image_url=str(option.image_url) if option.image_url else None,
            image_alt_text=clean(option.image_alt_text),
            is_correct=option.is_correct,
            display_order=position,
        ))

    if data.numeric_answer:
        question.numeric_answer = QuestionNumericAnswer(correct_value=data.numeric_answer.correct_value, tolerance=data.numeric_answer.tolerance)
    for accepted in data.accepted_text_answers or []:
        question.accepted_text_answers.append(QuestionTextAnswer(accepted_answer=accepted.strip(), normalized_answer=normalize_text(accepted)))
    if data.question_type == QuestionType.MATCHING:
        question.structured_config = {"pairs": [{"left": x.left.strip(), "right": x.right.strip()} for x in data.matching_pairs or []]}
    elif data.question_type == QuestionType.ORDERING:
        question.structured_config = {"correct_order": [x.strip() for x in data.ordering_items or []]}


def clean(value):
    if value is None:
        return None
    value = value.strip()
    return value or None
