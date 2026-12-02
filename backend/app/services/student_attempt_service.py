import hashlib,hmac,random,secrets,uuid
from datetime import datetime,timedelta,timezone
from decimal import Decimal
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session,joinedload,selectinload
from app.models.question import Question,QuestionType
from app.models.quiz import Quiz,QuizStatus
from app.models.quiz_attempt import AttemptStatus,QuizAttempt
from app.models.student_answer import StudentAnswer
from app.models.student_answer_selection import StudentAnswerSelection
from app.schemas.question import normalize_text
from app.schemas.student_attempt import SaveAnswerRequest,StartAttemptRequest

OPTION_TYPES={QuestionType.SINGLE_CHOICE,QuestionType.MULTIPLE_CHOICE,QuestionType.TRUE_FALSE,QuestionType.IMAGE_SINGLE_CHOICE,QuestionType.IMAGE_MULTIPLE_CHOICE}
SINGLE_TYPES={QuestionType.SINGLE_CHOICE,QuestionType.TRUE_FALSE,QuestionType.IMAGE_SINGLE_CHOICE}
MULTI_TYPES={QuestionType.MULTIPLE_CHOICE,QuestionType.IMAGE_MULTIPLE_CHOICE}

def utc_now():return datetime.now(timezone.utc)
def hash_attempt_token(token):return hashlib.sha256(token.encode()).hexdigest()

def load_published_quiz(database,quiz_id):
    quiz=database.scalar(select(Quiz).options(selectinload(Quiz.questions)).where(Quiz.id==quiz_id,Quiz.status==QuizStatus.PUBLISHED))
    if quiz is None:raise HTTPException(404,"Kuis tidak ditemukan atau sudah ditutup.")
    return quiz

def start_attempt(database:Session,quiz_id:uuid.UUID,attempt_data:StartAttemptRequest):
    quiz=load_published_quiz(database,quiz_id)
    if attempt_data.student_grade!=quiz.grade:raise HTTPException(422,f"Kuis ini dibuat untuk Kelas {quiz.grade}.")
    now=utc_now();token=secrets.token_urlsafe(48)
    attempt=QuizAttempt(quiz_id=quiz.id,student_name=attempt_data.student_name.strip(),student_grade=attempt_data.student_grade,access_token_hash=hash_attempt_token(token),started_at=now,expires_at=now+timedelta(minutes=quiz.duration_minutes),status=AttemptStatus.IN_PROGRESS,score=0,maximum_score=0,percentage=0)
    database.add(attempt);database.commit();database.refresh(attempt);return attempt,token,quiz

def load_attempt(database:Session,attempt_id:uuid.UUID,raw_token:str):
    attempt=database.scalar(select(QuizAttempt).options(joinedload(QuizAttempt.quiz),selectinload(QuizAttempt.student_answers).selectinload(StudentAnswer.selections)).where(QuizAttempt.id==attempt_id))
    if attempt is None:raise HTTPException(404,"Percobaan kuis tidak ditemukan.")
    if not hmac.compare_digest(attempt.access_token_hash,hash_attempt_token(raw_token)):raise HTTPException(401,"Token percobaan tidak valid.")
    finalize_if_expired(database,attempt);return attempt

def load_attempt_questions(database,attempt):
    return list(database.scalars(select(Question).options(selectinload(Question.answer_options)).where(Question.quiz_id==attempt.quiz_id).order_by(Question.display_order)).unique().all())

def save_answer(database:Session,attempt:QuizAttempt,question_id:uuid.UUID,answer_data:SaveAnswerRequest):
    ensure_attempt_active(attempt)
    question=database.scalar(select(Question).options(selectinload(Question.answer_options)).where(Question.id==question_id,Question.quiz_id==attempt.quiz_id))
    if question is None:raise HTTPException(404,"Pertanyaan tidak ditemukan.")
    validate_answer_format(question,answer_data)
    answer=database.scalar(select(StudentAnswer).options(selectinload(StudentAnswer.selections)).where(StudentAnswer.attempt_id==attempt.id,StudentAnswer.question_id==question.id))
    if answer is None:answer=StudentAnswer(attempt_id=attempt.id,question_id=question.id);database.add(answer);database.flush()
    answer.numeric_answer=None;answer.text_answer=None;answer.structured_answer=None;answer.is_correct=None;answer.marks_awarded=0;answer.selections.clear();database.flush()
    if answer_data.selected_option_ids is not None:
        valid={o.id for o in question.answer_options};chosen=set(answer_data.selected_option_ids)
        if not chosen.issubset(valid):raise HTTPException(422,"Salah satu pilihan tidak valid.")
        for oid in chosen:answer.selections.append(StudentAnswerSelection(answer_option_id=oid))
    elif answer_data.numeric_answer is not None:answer.numeric_answer=answer_data.numeric_answer
    elif answer_data.text_answer is not None:answer.text_answer=answer_data.text_answer.strip()
    else:answer.structured_answer=answer_data.structured_answer
    answer.answered_at=utc_now();database.commit();database.refresh(answer);return answer

def validate_answer_format(question,data):
    if question.question_type in OPTION_TYPES:
        if data.selected_option_ids is None:raise HTTPException(422,"Format jawaban tidak sesuai.")
        count=len(set(data.selected_option_ids))
        if question.question_type in SINGLE_TYPES and count!=1:raise HTTPException(422,"Pilih tepat satu jawaban.")
        if question.question_type in MULTI_TYPES and count<1:raise HTTPException(422,"Pilih minimal satu jawaban.")
    elif question.question_type==QuestionType.NUMERIC and data.numeric_answer is None:raise HTTPException(422,"Jawaban angka diperlukan.")
    elif question.question_type in {QuestionType.SHORT_TEXT,QuestionType.FILL_BLANK} and not (data.text_answer or "").strip():raise HTTPException(422,"Jawaban teks diperlukan.")
    elif question.question_type in {QuestionType.MATCHING,QuestionType.ORDERING} and data.structured_answer is None:raise HTTPException(422,"Jawaban terstruktur diperlukan.")

def ensure_attempt_active(attempt):
    if attempt.status!=AttemptStatus.IN_PROGRESS:raise HTTPException(409,"Kuis sudah dikumpulkan.")
    if utc_now()>=attempt.expires_at:raise HTTPException(409,"Waktu kuis telah habis.")

def finalize_if_expired(database:Session,attempt:QuizAttempt):
    if attempt.status==AttemptStatus.IN_PROGRESS and utc_now()>=attempt.expires_at:score_attempt(database=database,attempt=attempt,final_status=AttemptStatus.AUTO_SUBMITTED)

def submit_attempt(database:Session,attempt:QuizAttempt)->QuizAttempt:
    if attempt.status!=AttemptStatus.IN_PROGRESS:return attempt
    final_status=AttemptStatus.AUTO_SUBMITTED if utc_now()>=attempt.expires_at else AttemptStatus.SUBMITTED
    score_attempt(database=database,attempt=attempt,final_status=final_status);return attempt

def score_attempt(database:Session,attempt:QuizAttempt,final_status:AttemptStatus)->None:
    try:
        questions=list(database.scalars(select(Question).options(selectinload(Question.answer_options),joinedload(Question.numeric_answer),selectinload(Question.accepted_text_answers)).where(Question.quiz_id==attempt.quiz_id).order_by(Question.display_order)).unique().all())
        answers=list(database.scalars(select(StudentAnswer).options(selectinload(StudentAnswer.selections)).where(StudentAnswer.attempt_id==attempt.id)).unique().all())
        amap={a.question_id:a for a in answers};total=0;maximum=sum(q.marks for q in questions)
        for q in questions:
            ans=amap.get(q.id)
            if ans is None:continue
            ok=evaluate_answer(q,ans);ans.is_correct=ok;ans.marks_awarded=q.marks if ok else 0;total+=ans.marks_awarded
        percentage=round(total*100/maximum,2) if maximum else 0.0
        attempt.score=total;attempt.maximum_score=maximum;attempt.percentage=percentage;attempt.passed=percentage>=attempt.quiz.passing_percentage;attempt.status=final_status;attempt.submitted_at=utc_now()
        database.commit();database.refresh(attempt)
    except Exception:
        database.rollback();raise

def evaluate_answer(question,answer):
    if question.question_type in OPTION_TYPES:
        selected={x.answer_option_id for x in answer.selections};correct={x.id for x in question.answer_options if x.is_correct};return bool(selected) and selected==correct
    if question.question_type==QuestionType.NUMERIC:
        return answer.numeric_answer is not None and question.numeric_answer is not None and abs(Decimal(str(answer.numeric_answer))-Decimal(str(question.numeric_answer.correct_value)))<=Decimal(str(question.numeric_answer.tolerance))
    if question.question_type in {QuestionType.SHORT_TEXT,QuestionType.FILL_BLANK}:
        return bool(answer.text_answer) and normalize_text(answer.text_answer) in {x.normalized_answer for x in question.accepted_text_answers}
    if question.question_type==QuestionType.ORDERING:return isinstance(answer.structured_answer,list) and answer.structured_answer==(question.structured_config or {}).get("correct_order",[])
    if question.question_type==QuestionType.MATCHING:
        try:
            expected={(normalize_text(x["left"]),normalize_text(x["right"])) for x in (question.structured_config or {}).get("pairs",[])}
            submitted={(normalize_text(x["left"]),normalize_text(x["right"])) for x in answer.structured_answer}
            return submitted==expected
        except Exception:return False
    return False

def build_safe_question(question,saved_answer):
    options=[{"id":o.id,"option_text":o.option_text,"image_url":o.image_url,"image_alt_text":o.image_alt_text,"display_order":o.display_order} for o in question.answer_options]
    left=[];right=[];ordering=[]
    if question.question_type==QuestionType.MATCHING:
        pairs=(question.structured_config or {}).get("pairs",[]);left=[{"id":f"left-{i}","text":x["left"]} for i,x in enumerate(pairs,1)];right=[{"id":f"right-{i}","text":x["right"]} for i,x in enumerate(pairs,1)];random.shuffle(right)
    if question.question_type==QuestionType.ORDERING:ordering=list((question.structured_config or {}).get("correct_order",[]));random.shuffle(ordering)
    return {"id":question.id,"question_type":question.question_type,"question_text":question.question_text,"marks":question.marks,"display_order":question.display_order,"image_url":question.image_url,"image_alt_text":question.image_alt_text,"is_required":question.is_required,"answer_options":options,"matching_left_items":left,"matching_right_items":right,"ordering_items":ordering,"selected_option_ids":[x.answer_option_id for x in saved_answer.selections] if saved_answer else [],"numeric_answer":saved_answer.numeric_answer if saved_answer else None,"text_answer":saved_answer.text_answer if saved_answer else None,"structured_answer":saved_answer.structured_answer if saved_answer else None}
