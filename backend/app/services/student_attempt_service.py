import hashlib
import hmac
import random
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.question import Question, QuestionType
from app.models.quiz import Quiz, QuizStatus, TimerMode
from app.models.quiz_attempt import AttemptStatus, QuizAttempt
from app.models.student_answer import StudentAnswer
from app.models.student_answer_selection import StudentAnswerSelection
from app.schemas.question import normalize_text
from app.schemas.student_attempt import SaveAnswerRequest, StartAttemptRequest

OPTION_TYPES = {QuestionType.SINGLE_CHOICE, QuestionType.MULTIPLE_CHOICE, QuestionType.TRUE_FALSE, QuestionType.IMAGE_SINGLE_CHOICE, QuestionType.IMAGE_MULTIPLE_CHOICE}
SINGLE_TYPES = {QuestionType.SINGLE_CHOICE, QuestionType.TRUE_FALSE, QuestionType.IMAGE_SINGLE_CHOICE}
MULTI_TYPES = {QuestionType.MULTIPLE_CHOICE, QuestionType.IMAGE_MULTIPLE_CHOICE}


def utc_now():
    return datetime.now(timezone.utc)


def hash_attempt_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


def load_published_quiz(database, quiz_id):
    quiz = database.scalar(select(Quiz).options(selectinload(Quiz.questions)).where(Quiz.id == quiz_id, Quiz.status == QuizStatus.PUBLISHED))
    if quiz is None:
        raise HTTPException(404, "Kuis tidak ditemukan atau sudah ditutup.")
    return quiz


def start_attempt(database: Session, quiz_id: uuid.UUID, attempt_data: StartAttemptRequest):
    quiz = load_published_quiz(database, quiz_id)
    if attempt_data.student_grade != quiz.grade:
        raise HTTPException(422, f"Kuis ini dibuat untuk Kelas {quiz.grade}.")
    questions = sorted(quiz.questions, key=lambda question: question.display_order)
    if not questions:
        raise HTTPException(409, "Kuis belum memiliki pertanyaan.")
    now = utc_now()
    token = secrets.token_urlsafe(48)
    total_seconds = sum(question.time_limit_seconds or 0 for question in questions)
    if quiz.timer_mode == TimerMode.PER_QUESTION:
        first_limit = questions[0].time_limit_seconds
        if first_limit is None:
            raise HTTPException(409, "Timer soal pertama belum dikonfigurasi.")
        expires_at = now + timedelta(seconds=total_seconds + 300)
        question_started_at = now
        question_expires_at = now + timedelta(seconds=first_limit)
    else:
        expires_at = now + timedelta(minutes=quiz.duration_minutes)
        question_started_at = None
        question_expires_at = None
    attempt = QuizAttempt(
        quiz_id=quiz.id,
        student_name=attempt_data.student_name.strip(),
        student_grade=attempt_data.student_grade,
        access_token_hash=hash_attempt_token(token),
        started_at=now,
        expires_at=expires_at,
        current_question_order=1,
        question_started_at=question_started_at,
        question_expires_at=question_expires_at,
        status=AttemptStatus.IN_PROGRESS,
        score=0,
        maximum_score=0,
        percentage=0,
    )
    database.add(attempt)
    database.commit()
    database.refresh(attempt)
    return attempt, token, quiz


def load_attempt(database: Session, attempt_id: uuid.UUID, raw_token: str):
    attempt = database.scalar(select(QuizAttempt).options(joinedload(QuizAttempt.quiz), selectinload(QuizAttempt.student_answers).selectinload(StudentAnswer.selections)).where(QuizAttempt.id == attempt_id))
    if attempt is None:
        raise HTTPException(404, "Percobaan kuis tidak ditemukan.")
    if not hmac.compare_digest(attempt.access_token_hash, hash_attempt_token(raw_token)):
        raise HTTPException(401, "Token percobaan tidak valid.")
    if attempt.status == AttemptStatus.IN_PROGRESS:
        if attempt.quiz.timer_mode == TimerMode.OVERALL and utc_now() >= attempt.expires_at:
            score_attempt(database=database, attempt=attempt, final_status=AttemptStatus.AUTO_SUBMITTED)
        elif attempt.quiz.timer_mode == TimerMode.PER_QUESTION:
            advance_expired_questions(database, attempt)
    return attempt


def load_attempt_questions(database, attempt):
    query = select(Question).options(selectinload(Question.answer_options)).where(Question.quiz_id == attempt.quiz_id)
    if attempt.quiz.timer_mode == TimerMode.PER_QUESTION and attempt.status == AttemptStatus.IN_PROGRESS:
        query = query.where(Question.display_order == attempt.current_question_order)
    return list(database.scalars(query.order_by(Question.display_order)).unique().all())


def get_all_questions(database, attempt):
    return list(database.scalars(select(Question).options(selectinload(Question.answer_options), joinedload(Question.numeric_answer), selectinload(Question.accepted_text_answers)).where(Question.quiz_id == attempt.quiz_id).order_by(Question.display_order)).unique().all())


def save_answer(database: Session, attempt: QuizAttempt, question_id: uuid.UUID, answer_data: SaveAnswerRequest):
    ensure_attempt_active(attempt)
    question = database.scalar(select(Question).options(selectinload(Question.answer_options)).where(Question.id == question_id, Question.quiz_id == attempt.quiz_id))
    if question is None:
        raise HTTPException(404, "Pertanyaan tidak ditemukan.")
    if attempt.quiz.timer_mode == TimerMode.PER_QUESTION:
        if question.display_order != attempt.current_question_order:
            raise HTTPException(409, "Pertanyaan ini sudah ditutup atau belum dimulai.")
        if attempt.question_expires_at is None or utc_now() >= attempt.question_expires_at:
            raise HTTPException(409, "Waktu untuk pertanyaan ini telah habis.")
    validate_answer_format(question, answer_data)
    answer = database.scalar(select(StudentAnswer).options(selectinload(StudentAnswer.selections)).where(StudentAnswer.attempt_id == attempt.id, StudentAnswer.question_id == question.id))
    if answer is None:
        answer = StudentAnswer(attempt_id=attempt.id, question_id=question.id)
        database.add(answer)
        database.flush()
    answer.numeric_answer = None
    answer.text_answer = None
    answer.structured_answer = None
    answer.is_correct = None
    answer.marks_awarded = 0
    answer.selections.clear()
    database.flush()
    if answer_data.selected_option_ids is not None:
        valid = {option.id for option in question.answer_options}
        chosen = set(answer_data.selected_option_ids)
        if not chosen.issubset(valid):
            raise HTTPException(422, "Salah satu pilihan tidak valid.")
        for option_id in chosen:
            answer.selections.append(StudentAnswerSelection(answer_option_id=option_id))
    elif answer_data.numeric_answer is not None:
        answer.numeric_answer = answer_data.numeric_answer
    elif answer_data.text_answer is not None:
        answer.text_answer = answer_data.text_answer.strip()
    else:
        answer.structured_answer = answer_data.structured_answer
    answer.answered_at = utc_now()
    database.commit()
    database.refresh(answer)
    return answer


def validate_answer_format(question, data):
    if question.question_type in OPTION_TYPES:
        if data.selected_option_ids is None:
            raise HTTPException(422, "Format jawaban tidak sesuai.")
        count = len(set(data.selected_option_ids))
        if question.question_type in SINGLE_TYPES and count != 1:
            raise HTTPException(422, "Pilih tepat satu jawaban.")
        if question.question_type in MULTI_TYPES and count < 1:
            raise HTTPException(422, "Pilih minimal satu jawaban.")
    elif question.question_type == QuestionType.NUMERIC and data.numeric_answer is None:
        raise HTTPException(422, "Jawaban angka diperlukan.")
    elif question.question_type in {QuestionType.SHORT_TEXT, QuestionType.FILL_BLANK} and not (data.text_answer or "").strip():
        raise HTTPException(422, "Jawaban teks diperlukan.")
    elif question.question_type in {QuestionType.MATCHING, QuestionType.ORDERING} and data.structured_answer is None:
        raise HTTPException(422, "Jawaban terstruktur diperlukan.")


def ensure_attempt_active(attempt):
    if attempt.status != AttemptStatus.IN_PROGRESS:
        raise HTTPException(409, "Kuis sudah dikumpulkan.")
    if attempt.quiz.timer_mode == TimerMode.OVERALL and utc_now() >= attempt.expires_at:
        raise HTTPException(409, "Waktu kuis telah habis.")


def advance_question(database: Session, attempt: QuizAttempt):
    ensure_attempt_active(attempt)
    if attempt.quiz.timer_mode != TimerMode.PER_QUESTION:
        raise HTTPException(409, "Endpoint ini hanya untuk timer per soal.")
    questions = get_all_questions(database, attempt)
    if attempt.current_question_order >= len(questions):
        score_attempt(database, attempt, AttemptStatus.SUBMITTED)
        return None
    attempt.current_question_order += 1
    next_question = questions[attempt.current_question_order - 1]
    now = utc_now()
    attempt.question_started_at = now
    attempt.question_expires_at = now + timedelta(seconds=next_question.time_limit_seconds or 60)
    database.commit()
    database.refresh(attempt)
    return next_question


def advance_expired_questions(database: Session, attempt: QuizAttempt):
    if attempt.status != AttemptStatus.IN_PROGRESS or attempt.quiz.timer_mode != TimerMode.PER_QUESTION:
        return
    questions = get_all_questions(database, attempt)
    now = utc_now()
    while attempt.status == AttemptStatus.IN_PROGRESS and attempt.question_expires_at is not None and now >= attempt.question_expires_at:
        if attempt.current_question_order >= len(questions):
            score_attempt(database, attempt, AttemptStatus.AUTO_SUBMITTED)
            return
        attempt.current_question_order += 1
        next_question = questions[attempt.current_question_order - 1]
        attempt.question_started_at = now
        attempt.question_expires_at = now + timedelta(seconds=next_question.time_limit_seconds or 60)
        database.commit()
        database.refresh(attempt)


def submit_attempt(database: Session, attempt: QuizAttempt) -> QuizAttempt:
    if attempt.status != AttemptStatus.IN_PROGRESS:
        return attempt
    final_status = AttemptStatus.AUTO_SUBMITTED if utc_now() >= attempt.expires_at else AttemptStatus.SUBMITTED
    score_attempt(database=database, attempt=attempt, final_status=final_status)
    return attempt


def score_attempt(database: Session, attempt: QuizAttempt, final_status: AttemptStatus):
    try:
        questions = get_all_questions(database, attempt)
        answers = list(database.scalars(select(StudentAnswer).options(selectinload(StudentAnswer.selections)).where(StudentAnswer.attempt_id == attempt.id)).unique().all())
        answer_map = {answer.question_id: answer for answer in answers}
        total = 0
        maximum = sum(question.marks for question in questions)
        for question in questions:
            answer = answer_map.get(question.id)
            if answer is None:
                continue
            correct = evaluate_answer(question, answer)
            answer.is_correct = correct
            answer.marks_awarded = question.marks if correct else 0
            total += answer.marks_awarded
        percentage = round(total * 100 / maximum, 2) if maximum else 0.0
        attempt.score = total
        attempt.maximum_score = maximum
        attempt.percentage = percentage
        attempt.passed = percentage >= attempt.quiz.passing_percentage
        attempt.status = final_status
        attempt.submitted_at = utc_now()
        database.commit()
        database.refresh(attempt)
    except Exception:
        database.rollback()
        raise


def evaluate_answer(question, answer):
    if question.question_type in OPTION_TYPES:
        selected = {selection.answer_option_id for selection in answer.selections}
        correct = {option.id for option in question.answer_options if option.is_correct}
        return bool(selected) and selected == correct
    if question.question_type == QuestionType.NUMERIC:
        return answer.numeric_answer is not None and question.numeric_answer is not None and abs(Decimal(str(answer.numeric_answer)) - Decimal(str(question.numeric_answer.correct_value))) <= Decimal(str(question.numeric_answer.tolerance))
    if question.question_type in {QuestionType.SHORT_TEXT, QuestionType.FILL_BLANK}:
        return bool(answer.text_answer) and normalize_text(answer.text_answer) in {item.normalized_answer for item in question.accepted_text_answers}
    if question.question_type == QuestionType.ORDERING:
        return isinstance(answer.structured_answer, list) and answer.structured_answer == (question.structured_config or {}).get("correct_order", [])
    if question.question_type == QuestionType.MATCHING:
        try:
            expected = {(normalize_text(item["left"]), normalize_text(item["right"])) for item in (question.structured_config or {}).get("pairs", [])}
            submitted = {(normalize_text(item["left"]), normalize_text(item["right"])) for item in answer.structured_answer}
            return submitted == expected
        except Exception:
            return False
    return False


def build_safe_question(question, saved_answer):
    options = [{"id": option.id, "option_text": option.option_text, "image_url": option.image_url, "image_alt_text": option.image_alt_text, "display_order": option.display_order} for option in question.answer_options]
    left, right, ordering = [], [], []
    if question.question_type == QuestionType.MATCHING:
        pairs = (question.structured_config or {}).get("pairs", [])
        left = [{"id": f"left-{index}", "text": item["left"]} for index, item in enumerate(pairs, 1)]
        right = [{"id": f"right-{index}", "text": item["right"]} for index, item in enumerate(pairs, 1)]
        random.shuffle(right)
    if question.question_type == QuestionType.ORDERING:
        ordering = list((question.structured_config or {}).get("correct_order", []))
        random.shuffle(ordering)
    return {
        "id": question.id,
        "question_type": question.question_type,
        "question_text": question.question_text,
        "marks": question.marks,
        "display_order": question.display_order,
        "time_limit_seconds": question.time_limit_seconds,
        "image_url": question.image_url,
        "image_alt_text": question.image_alt_text,
        "is_required": question.is_required,
        "answer_options": options,
        "matching_left_items": left,
        "matching_right_items": right,
        "ordering_items": ordering,
        "selected_option_ids": [item.answer_option_id for item in saved_answer.selections] if saved_answer else [],
        "numeric_answer": saved_answer.numeric_answer if saved_answer else None,
        "text_answer": saved_answer.text_answer if saved_answer else None,
        "structured_answer": saved_answer.structured_answer if saved_answer else None,
    }
