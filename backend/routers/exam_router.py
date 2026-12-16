from typing import List, Optional
from controllers.exam_controller import (
    get_student_history,
    list_active_questions_by_chapter,
    list_chapters_by_subject,
    record_test_session,
    verify_flashcard_answer,
    get_curriculum_for_class,
    submit_exam_session,
    get_test_result_review,
    get_mistakes_deck_for_chapter,
)
from database import get_db
from fastapi import APIRouter, Depends, Query
from schemas.exam_schemas import (
    AnswerCheckRequest,
    AnswerCheckResponse,
    ChapterRead,
    FinalizeSessionRequest,
    HistoricalResultRead,
    QuestionRead,
    ExamSubmission,      # <--- Add this import
)
from sqlalchemy.orm import Session

router = APIRouter(prefix="/api/exams", tags=["Exams"])


# Get all chapters under a specific subject
@router.get("/subjects/{subject_id}/chapters", response_model=List[ChapterRead])
def get_chapters(subject_id: int, db: Session = Depends(get_db)):
    return list_chapters_by_subject(db, subject_id)


# Fetch active flashcard questions for a chapter
@router.get("/chapters/{chapter_id}/questions", response_model=List[QuestionRead])
def get_chapter_questions(
    chapter_id: int,
    student_id: Optional[int] = Query(None),
    db: Session = Depends(get_db)
):
    return list_active_questions_by_chapter(db, chapter_id, student_id=student_id)


# Immediate evaluation of a single selected flashcard option
@router.post("/check-answer", response_model=AnswerCheckResponse)
def check_answer(payload: AnswerCheckRequest, db: Session = Depends(get_db)):
    return verify_flashcard_answer(db, payload)


# Save session score upon completion (legacy endpoint)
@router.post("/finalize")
def finalize_session(payload: FinalizeSessionRequest, db: Session = Depends(get_db)):
    return record_test_session(db, payload)


# Submit full session deck and receive score breakdown (NEW ENDPOINT)
@router.post("/submit")
def submit_exam(payload: ExamSubmission, db: Session = Depends(get_db)):
    return submit_exam_session(db, payload)


# Get past 5 test performances for the student
@router.get("/history/{student_name}", response_model=List[HistoricalResultRead])
def get_history(student_name: str, db: Session = Depends(get_db)):
    return get_student_history(db, student_name)


@router.get("/classes/{class_id}/decks")
def get_decks_by_class(
    class_id: int,
    student_id: Optional[int] = Query(None),
    db: Session = Depends(get_db)
):
    return get_curriculum_for_class(db, class_id, student_id=student_id)


# Detailed item-by-item review of any past test attempt
@router.get("/results/{result_id}/review")
def review_test_result(result_id: int, db: Session = Depends(get_db)):
    return get_test_result_review(db, result_id)


# Generate a focused practice deck containing only missed questions from the latest attempt
@router.post("/chapters/{chapter_id}/mistakes-deck")
def get_chapter_mistakes_deck(
    chapter_id: int,
    student_id: int = Query(...),
    db: Session = Depends(get_db)
):
    return get_mistakes_deck_for_chapter(db, chapter_id=chapter_id, student_id=student_id)