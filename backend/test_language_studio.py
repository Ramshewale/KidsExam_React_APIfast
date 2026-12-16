from database import SessionLocal
import models.academic, models.exam, models.language, models.question, models.user
from models.academic import AcademicClass
from models.language import StudentWordProgress
from models.user import Student
from controllers.exam_controller import (
    get_curriculum_for_class,
    list_active_questions_by_chapter,
    submit_exam_session,
    verify_flashcard_answer,
)
from controllers.language_controller import (
    get_chapter_learn_payload,
    get_due_review_words,
    get_language_catalog,
    record_word_review,
)
from controllers.parent_controller import get_student_progress_report
from schemas.exam_schemas import AnswerCheckRequest, ExamSubmission, QuestionRead, QuestionSubmissionItem
from schemas.language_schemas import WordReviewRequest


def run_tests():
    db = SessionLocal()
    try:
        student = db.query(Student).first()
        assert student is not None, "Need at least one student in DB"
        cls8 = db.query(AcademicClass).filter(AcademicClass.name == "Class 08").first()
        target_class_id = cls8.id if cls8 else student.class_id

        # 1. School decks should NOT include Language Studio subjects
        school_decks = get_curriculum_for_class(db, target_class_id, student_id=student.id)
        assert all("German" not in d["subject_name"] and "Marathi" not in d["subject_name"] for d in school_decks)

        # 2. Language catalog returns English, German, Hindi, Marathi
        catalog = get_language_catalog(db, student_id=student.id)
        codes = {item["language_code"] for item in catalog}
        assert {"en", "de", "hi", "mr"}.issubset(codes), f"Missing languages in {codes}"

        # 3. Verify vocabulary learn payload & SRS review flow (German)
        de_track = next(item for item in catalog if item["language_code"] == "de")
        de_vocab_unit = next(u for u in de_track["units"] if u["unit_type"] == "VOCABULARY")
        learn_data = get_chapter_learn_payload(db, de_vocab_unit["chapter_id"], student_id=student.id)
        assert len(learn_data["words"]) >= 10
        first_word = learn_data["words"][0]

        # Reset progress for deterministic SRS assertion
        db.query(StudentWordProgress).filter(
            StudentWordProgress.student_id == student.id,
            StudentWordProgress.word_id == first_word["id"],
        ).delete()
        db.commit()

        expected_levels = ["LEARNING", "FAMILIAR", "FAMILIAR", "MASTERED"]
        for expected in expected_levels:
            rev_res = record_word_review(db, first_word["id"], WordReviewRequest(student_id=student.id, knew_it=True))
            assert rev_res["mastery_level"] == expected

        due = get_due_review_words(db, student_id=student.id, language_code="de")
        assert len(due) >= 1

        # 4. Verify Grammar lesson payload (Hindi & Marathi) with active access (student_id=None)
        for code in ("hi", "mr"):
            track = next(item for item in catalog if item["language_code"] == code)
            gram_unit = next(u for u in track["units"] if u["unit_type"] == "GRAMMAR")
            g_data = get_chapter_learn_payload(db, gram_unit["chapter_id"], student_id=None)
            assert g_data["lesson_content"] is not None
            assert len(g_data["lesson_content"]["rules"]) >= 2

        # 5. Verify practice deck & grading for TYPED_WORD, SENTENCE_ORDER, and MCQ
        qs = list_active_questions_by_chapter(db, de_vocab_unit["chapter_id"], student_id=student.id)
        assert len(qs) >= 8
        for q in qs:
            QuestionRead.model_validate(q)

        typed_q = next((q for q in qs if q.question_type == "TYPED_WORD"), None)
        order_q = next((q for q in qs if q.question_type == "SENTENCE_ORDER"), None)
        mcq_q = next((q for q in qs if q.question_type == "MCQ"), None)
        assert typed_q and order_q and mcq_q

        chk1 = verify_flashcard_answer(db, AnswerCheckRequest(question_id=typed_q.id, selected_option="  GROSS "))
        assert chk1.is_correct is True

        chk2 = verify_flashcard_answer(db, AnswerCheckRequest(question_id=order_q.id, selected_option=order_q.correct_answer))
        assert chk2.is_correct is True

        sub_res = submit_exam_session(
            db,
            ExamSubmission(
                student_id=student.id,
                chapter_id=de_vocab_unit["chapter_id"],
                total_duration_seconds=30,
                answers=[
                    QuestionSubmissionItem(question_id=typed_q.id, selected_answer="groß", time_spent_seconds=10),
                    QuestionSubmissionItem(question_id=order_q.id, selected_answer=order_q.correct_answer, time_spent_seconds=10),
                    QuestionSubmissionItem(
                        question_id=mcq_q.id,
                        selected_option_index=mcq_q.correct_option_index,
                        selected_answer=mcq_q.correct_answer,
                        time_spent_seconds=10,
                    ),
                ],
            ),
        )
        assert sub_res["score"] == 3 and sub_res["total_questions"] == 3

        # 6. Verify parent progress report includes language_progress
        rep = get_student_progress_report(db, student.id)
        assert len(rep["language_progress"]) >= 4

        print("ALL LANGUAGE STUDIO TESTS PASSED!")
    finally:
        db.close()


if __name__ == "__main__":
    run_tests()
