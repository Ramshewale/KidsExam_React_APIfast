from database import SessionLocal
from models.user import Parent, Student
from models.academic import AcademicClass, Subject, Chapter
from models.question import Question
from models.exam import TestResult, TestAttemptItem
from schemas.exam_schemas import ExamSubmission, QuestionSubmissionItem
from controllers.exam_controller import (
    submit_exam_session,
    get_test_result_review,
    get_mistakes_deck_for_chapter,
)
from datetime import datetime

db = SessionLocal()
try:
    # 1. Get or create test student
    student = db.query(Student).first()
    chapter = db.query(Chapter).first()
    questions = db.query(Question).filter(Question.chapter_id == chapter.id).limit(3).all()
    
    assert len(questions) >= 2, "Need at least 2 questions in chapter to test"
    
    q1 = questions[0]
    q2 = questions[1]
    
    # Intentionally submit 1 correct, 1 incorrect
    sub_payload = ExamSubmission(
        student_id=student.id,
        chapter_id=chapter.id,
        total_duration_seconds=45,
        answers=[
            QuestionSubmissionItem(
                question_id=q1.id,
                selected_option_index=q1.correct_option_index,
                selected_answer=q1.correct_answer,
                time_spent_seconds=20,
            ),
            QuestionSubmissionItem(
                question_id=q2.id,
                selected_option_index=(q2.correct_option_index + 1) % len(q2.options), # Wrong answer!
                selected_answer="Wrong Choice",
                time_spent_seconds=25,
            )
        ]
    )
    
    submit_res = submit_exam_session(db, sub_payload)
    print("Test submitted successfully! Result ID:", submit_res["id"])
    print("Score:", submit_res["score"], "/", submit_res["total_questions"])
    assert submit_res["score"] == 1
    assert submit_res["total_questions"] == 2

    # 2. Verify attempt items in database
    attempts = db.query(TestAttemptItem).filter(TestAttemptItem.test_result_id == submit_res["id"]).all()
    print("TestAttemptItem records saved in DB:", len(attempts))
    assert len(attempts) == 2
    
    # 3. Test review endpoint
    review = get_test_result_review(db, submit_res["id"])
    print("Review fetched successfully! Chapter:", review["chapter_name"])
    print("Breakdown items count:", len(review["breakdown"]))
    assert len(review["breakdown"]) == 2
    assert review["breakdown"][0]["is_correct"] == True
    assert review["breakdown"][1]["is_correct"] == False
    assert review["breakdown"][1]["explanation"] is not None or review["breakdown"][1]["correct_answer"] != ""

    # 4. Test mistakes deck generation
    mistakes_deck = get_mistakes_deck_for_chapter(db, chapter.id, student.id)
    print("Mistakes deck generated! Message:", mistakes_deck["message"])
    print("Mistakes count:", mistakes_deck["mistake_count"])
    assert mistakes_deck["mistake_count"] == 1
    assert mistakes_deck["questions"][0]["id"] == q2.id

    # 5. Check student streak
    db.refresh(student)
    print("Student practice streak:", student.streak_days, "Last active:", student.last_active_date)
    assert student.streak_days >= 1

    print("ALL MILESTONE 3 TESTS PASSED SUCCESSFULLY!")
finally:
    db.close()
