import uuid
from fastapi import APIRouter
from app.api.dependencies import CurrentAdmin, DatabaseSession
from app.schemas.admin_result import AdminAttemptAnswerResponse, AdminAttemptDetailResponse, AdminAttemptSummary, AdminQuizResultsResponse, AdminSelectedOptionResponse
from app.services.admin_result_service import calculate_time_taken_seconds, get_admin_attempt, list_quiz_results

router=APIRouter(prefix="/api/admin",tags=["Admin Results"])

@router.get("/quizzes/{quiz_id}/results",response_model=AdminQuizResultsResponse)
def get_quiz_results(quiz_id:uuid.UUID,database:DatabaseSession,current_admin:CurrentAdmin):
    result=list_quiz_results(database=database,quiz_id=quiz_id,admin=current_admin)
    quiz=result["quiz"];attempts=result["attempts"]
    return AdminQuizResultsResponse(
        quiz_id=quiz.id,quiz_title=quiz.title,grade=quiz.grade,total_attempts=len(attempts),
        completed_attempts=result["completed_attempts"],in_progress_attempts=result["in_progress_attempts"],
        passed_attempts=result["passed_attempts"],failed_attempts=result["failed_attempts"],
        average_percentage=result["average_percentage"],highest_percentage=result["highest_percentage"],lowest_percentage=result["lowest_percentage"],
        items=[AdminAttemptSummary(attempt_id=a.id,student_name=a.student_name,student_grade=a.student_grade,status=a.status,started_at=a.started_at,expires_at=a.expires_at,submitted_at=a.submitted_at,time_taken_seconds=calculate_time_taken_seconds(a),score=a.score,maximum_score=a.maximum_score,percentage=a.percentage,passed=a.passed) for a in attempts],
    )

@router.get("/attempts/{attempt_id}",response_model=AdminAttemptDetailResponse)
def get_attempt_result(attempt_id:uuid.UUID,database:DatabaseSession,current_admin:CurrentAdmin):
    attempt,questions,answers_by_question=get_admin_attempt(database=database,attempt_id=attempt_id,admin=current_admin)
    answer_items=[]
    for question in questions:
        answer=answers_by_question.get(question.id)
        selected=[]
        if answer:
            for selection in answer.selections:
                option=selection.answer_option
                selected.append(AdminSelectedOptionResponse(
                    option_id=option.id,option_text=option.option_text,image_url=option.image_url,
                    image_alt_text=option.image_alt_text,is_correct=option.is_correct,
                ))
        answer_items.append(AdminAttemptAnswerResponse(
            question_id=question.id,display_order=question.display_order,question_type=question.question_type,
            question_text=question.question_text,marks=question.marks,image_url=question.image_url,
            image_alt_text=question.image_alt_text,selected_options=selected,
            numeric_answer=answer.numeric_answer if answer else None,text_answer=answer.text_answer if answer else None,
            structured_answer=answer.structured_answer if answer else None,is_correct=answer.is_correct if answer else None,
            marks_awarded=answer.marks_awarded if answer else 0,explanation=question.explanation,
        ))
    return AdminAttemptDetailResponse(
        attempt_id=attempt.id,quiz_id=attempt.quiz_id,quiz_title=attempt.quiz.title,student_name=attempt.student_name,
        student_grade=attempt.student_grade,status=attempt.status,started_at=attempt.started_at,expires_at=attempt.expires_at,
        submitted_at=attempt.submitted_at,time_taken_seconds=calculate_time_taken_seconds(attempt),score=attempt.score,
        maximum_score=attempt.maximum_score,percentage=attempt.percentage,passed=attempt.passed,answers=answer_items,
    )
