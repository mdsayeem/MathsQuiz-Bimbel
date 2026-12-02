import secrets,string,uuid
from datetime import datetime,timezone
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session,selectinload
from app.models.question import Question,QuestionType
from app.models.quiz import Quiz,QuizStatus
from app.models.user import User
from app.services.quiz_service import get_owned_quiz

OPTION_TYPES={QuestionType.SINGLE_CHOICE,QuestionType.MULTIPLE_CHOICE,QuestionType.TRUE_FALSE,QuestionType.IMAGE_SINGLE_CHOICE,QuestionType.IMAGE_MULTIPLE_CHOICE}
IMAGE_TYPES={QuestionType.IMAGE_SINGLE_CHOICE,QuestionType.IMAGE_MULTIPLE_CHOICE}

def get_quiz_with_questions(database,quiz_id,admin):
    quiz=database.scalar(select(Quiz).options(selectinload(Quiz.questions).selectinload(Question.answer_options),selectinload(Quiz.questions).joinedload(Question.numeric_answer),selectinload(Quiz.questions).selectinload(Question.accepted_text_answers)).where(Quiz.id==quiz_id,Quiz.created_by==admin.id))
    if quiz is None: raise HTTPException(404,"Kuis tidak ditemukan.")
    return quiz

def publish_quiz(database:Session,quiz_id:uuid.UUID,admin:User):
    quiz=get_quiz_with_questions(database,quiz_id,admin)
    if quiz.status!=QuizStatus.DRAFT: raise HTTPException(409,"Hanya kuis DRAFT yang dapat dipublikasikan.")
    errors=validate_quiz(quiz)
    if errors: raise HTTPException(422,{"message":"Kuis belum siap dipublikasikan.","errors":errors})
    quiz.quiz_code=generate_unique_quiz_code(database,quiz.grade);quiz.status=QuizStatus.PUBLISHED;quiz.published_at=datetime.now(timezone.utc)
    database.commit();database.refresh(quiz);return quiz

def close_quiz(database,quiz_id,admin):
    quiz=get_owned_quiz(database,quiz_id,admin)
    if quiz.status!=QuizStatus.PUBLISHED: raise HTTPException(409,"Hanya kuis PUBLISHED yang dapat ditutup.")
    quiz.status=QuizStatus.CLOSED;database.commit();database.refresh(quiz);return quiz

def generate_unique_quiz_code(database,grade):
    chars=string.ascii_uppercase+string.digits
    for _ in range(20):
        code=f"MATH{grade}-"+"".join(secrets.choice(chars) for _ in range(4))
        if database.scalar(select(Quiz.id).where(Quiz.quiz_code==code)) is None:return code
    raise HTTPException(503,"Kode kuis tidak dapat dibuat.")

def validate_quiz(quiz):
    if not quiz.questions:return ["Kuis harus memiliki minimal satu pertanyaan."]
    errors=[]
    for q in quiz.questions:
        for e in validate_question(q):errors.append(f"Soal {q.display_order}: {e}")
    return errors

def validate_question(q):
    errors=[]
    if q.question_type not in IMAGE_TYPES and (q.image_url or q.image_alt_text):errors.append("Gambar hanya untuk soal berbasis gambar.")
    if q.question_type in OPTION_TYPES:
        opts=q.answer_options
        if q.question_type==QuestionType.TRUE_FALSE and len(opts)!=2:errors.append("TRUE_FALSE harus memiliki dua pilihan.")
        elif q.question_type!=QuestionType.TRUE_FALSE and not 2<=len(opts)<=6:errors.append("Soal pilihan harus memiliki 2-6 pilihan.")
        for o in opts:
            text=(o.option_text or "").strip()
            if q.question_type in IMAGE_TYPES:
                if not text and not o.image_url:errors.append("Setiap pilihan harus memiliki teks atau gambar.")
            else:
                if not text:errors.append("Setiap pilihan wajib memiliki teks.")
                if o.image_url:errors.append("Gambar pilihan hanya untuk soal berbasis gambar.")
        correct=sum(o.is_correct for o in opts)
        if q.question_type in {QuestionType.SINGLE_CHOICE,QuestionType.TRUE_FALSE,QuestionType.IMAGE_SINGLE_CHOICE} and correct!=1:errors.append("Harus ada tepat satu jawaban benar.")
        if q.question_type in {QuestionType.MULTIPLE_CHOICE,QuestionType.IMAGE_MULTIPLE_CHOICE} and (correct<2 or correct==len(opts)):errors.append("Multiple choice harus memiliki minimal dua benar dan satu salah.")
    elif q.question_type==QuestionType.NUMERIC and q.numeric_answer is None:errors.append("Jawaban numerik belum dikonfigurasi.")
    elif q.question_type in {QuestionType.SHORT_TEXT,QuestionType.FILL_BLANK} and not q.accepted_text_answers:errors.append("Jawaban teks belum dikonfigurasi.")
    elif q.question_type==QuestionType.MATCHING and len((q.structured_config or {}).get("pairs",[]))<2:errors.append("Minimal dua pasangan wajib diberikan.")
    elif q.question_type==QuestionType.ORDERING and len((q.structured_config or {}).get("correct_order",[]))<2:errors.append("Minimal dua item urutan wajib diberikan.")
    return errors
