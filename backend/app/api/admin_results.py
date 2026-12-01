import uuid

from fastapi import APIRouter

from app.api.dependencies import CurrentAdmin, DatabaseSession
from app.schemas.admin_result import (
    AdminAttemptAnswerResponse,
    AdminAttemptDetailResponse,
    AdminAttemptSummary,
    AdminQuizResultsResponse,
    AdminSelectedOptionResponse,
)
from app.services.admin_result_service import (
    calculate_time_taken_seconds,
    get_admin_attempt,
    list_quiz_results,
)


router = APIRouter(
    prefix="/api/admin",
    tags=["Admin Results"],
)


@router.get(
    "/quizzes/{quiz_id}/results",
    response_model=AdminQuizResultsResponse,
)
def get_quiz_results(
    quiz_id: uuid.UUID,
    database: DatabaseSession,
    current_admin: CurrentAdmin,
):
    result = list_quiz_results(
        database=database,
        quiz_id=quiz_id,
        admin=current_admin,
    )

    quiz = result["quiz"]
    attempts = result["attempts"]

    return AdminQuizResultsResponse(
        quiz_id=quiz.id,
        quiz_title=quiz.title,
        grade=quiz.grade,
        total_attempts=len(attempts),
        completed_attempts=result[
            "completed_attempts"
        ],
        in_progress_attempts=result[
            "in_progress_attempts"
        ],
        passed_attempts=result[
            "passed_attempts"
        ],
        failed_attempts=result[
            "failed_attempts"
        ],
        average_percentage=result[
            "average_percentage"
        ],
        highest_percentage=result[
            "highest_percentage"
        ],
        lowest_percentage=result[
            "lowest_percentage"
        ],
        items=[
            AdminAttemptSummary(
                attempt_id=attempt.id,
                student_name=attempt.student_name,
                student_grade=attempt.student_grade,
                status=attempt.status,
                started_at=attempt.started_at,
                expires_at=attempt.expires_at,
                submitted_at=attempt.submitted_at,
                time_taken_seconds=(
                    calculate_time_taken_seconds(
                        attempt
                    )
                ),
                score=attempt.score,
                maximum_score=attempt.maximum_score,
                percentage=attempt.percentage,
                passed=attempt.passed,
            )
            for attempt in attempts
        ],
    )


@router.get(
    "/attempts/{attempt_id}",
    response_model=AdminAttemptDetailResponse,
)
def get_attempt_result(
    attempt_id: uuid.UUID,
    database: DatabaseSession,
    current_admin: CurrentAdmin,
):
    attempt, questions, answers_by_question = (
        get_admin_attempt(
            database=database,
            attempt_id=attempt_id,
            admin=current_admin,
        )
    )

    answer_items = []

    for question in questions:
        answer = answers_by_question.get(
            question.id
        )

        selected_options = []

        if answer is not None:
            selected_options = [
                AdminSelectedOptionResponse(
                    option_id=(
                        selection.answer_option.id
                    ),
                    option_text=(
                        selection.answer_option.option_text
                    ),
                    is_correct=(
                        selection.answer_option.is_correct
                    ),
                )
                for selection in answer.selections
            ]

        answer_items.append(
            AdminAttemptAnswerResponse(
                question_id=question.id,
                display_order=question.display_order,
                question_type=question.question_type,
                question_text=question.question_text,
                marks=question.marks,
                selected_options=selected_options,
                numeric_answer=(
                    answer.numeric_answer
                    if answer
                    else None
                ),
                text_answer=(
                    answer.text_answer
                    if answer
                    else None
                ),
                structured_answer=(
                    answer.structured_answer
                    if answer
                    else None
                ),
                is_correct=(
                    answer.is_correct
                    if answer
                    else None
                ),
                marks_awarded=(
                    answer.marks_awarded
                    if answer
                    else 0
                ),
                explanation=question.explanation,
            )
        )

    return AdminAttemptDetailResponse(
        attempt_id=attempt.id,
        quiz_id=attempt.quiz_id,
        quiz_title=attempt.quiz.title,
        student_name=attempt.student_name,
        student_grade=attempt.student_grade,
        status=attempt.status,
        started_at=attempt.started_at,
        expires_at=attempt.expires_at,
        submitted_at=attempt.submitted_at,
        time_taken_seconds=(
            calculate_time_taken_seconds(attempt)
        ),
        score=attempt.score,
        maximum_score=attempt.maximum_score,
        percentage=attempt.percentage,
        passed=attempt.passed,
        answers=answer_items,
    )