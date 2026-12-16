"""End-to-end verification for procedural math generator and 70/30 hybrid deck controller."""
import os
import sys
from datetime import datetime, timedelta

os.environ.setdefault("PYTHONIOENCODING", "utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal, ensure_schema_columns  # noqa: E402
from models.academic import AcademicClass, Subject, Chapter  # noqa: E402
from models.exam import TestResult, TestAttemptItem  # noqa: E402
from models.question import Question  # noqa: E402
from models.user import Parent, Student  # noqa: E402
from schemas.exam_schemas import (  # noqa: E402
    AnswerCheckRequest,
    ExamSubmission,
    QuestionSubmissionItem,
    QuestionRead,
)
from controllers.academic_controller import get_full_curriculum_tree  # noqa: E402
from controllers.admin_controller import list_admin_questions  # noqa: E402
from controllers.exam_controller import (  # noqa: E402
    list_active_questions_by_chapter,
    verify_flashcard_answer,
    submit_exam_session,
    get_curriculum_for_class,
    get_mistakes_deck_for_chapter,
    _prune_stale_generated_questions,
)
from controllers.parent_controller import get_student_progress_report  # noqa: E402
from services.math_generator import (  # noqa: E402
    TOPIC_GENERATORS,
    match_math_topic,
    generate_questions_for_topic,
    _norm_text,
)


def test_topic_matching():
    expected_matches = [
        ("Mathematics", "Squares and Cubes", "squares_and_cubes"),
        ("Mathematics", "Exponents", "exponents"),
        ("Mathematics", "Number System", "number_system"),
        ("Mathematics", "Quadrilaterals", "quadrilaterals"),
        ("Mathematics", "Playing with Number", "playing_with_number"),
        ("Mathematics", "Expansions", "expansions"),
        ("Mathematics", "Ratio and Proportion", "ratio_and_proportion"),
        ("Mathematics", "Percentage and its application", "percentage"),
        ("Mathematics", "Algebra play", "algebra_play"),
        ("Mathematics", "exploring some geometric themes", "geometric_themes"),
        ("Mathematics", "Pythagoras Theorem", "pythagoras_theorem"),
        ("Mathematics", "Direct and Inverse Proportion", "direct_and_inverse_proportion"),
        ("Mathematics", "Area of polygon", "area_of_polygon"),
        ("Mathematics", "Statistics and Data visualisation", "statistics"),
        ("Mathematics", "Fractions & Decimals", "fractions_and_decimals"),
    ]
    for subj, chap, expected_key in expected_matches:
        got = match_math_topic(subj, chap)
        assert got == expected_key, f"Expected {expected_key} for ({subj}, {chap}), got {got}"

    for subj, chap in [
        ("English", "Grammar Basics"),
        ("German", "Basic Words & Nouns"),
        ("Hindi", "Daily Words"),
        ("Marathi", "Words & Sentences"),
        ("Science", "Force and Pressure"),
        ("Mathematics", "Unrelated Topic XYZ"),
    ]:
        assert match_math_topic(subj, chap) is None, f"Unexpected match for ({subj}, {chap})"
    print("PASS: Topic matching verified for all 15 math topics and non-math exclusions.")


def test_all_generators():
    for topic_key in TOPIC_GENERATORS:
        for run in range(3):
            items = generate_questions_for_topic(topic_key, hard_count=6, medium_count=6, easy_count=2)
            assert len(items) == 14, f"{topic_key} run {run}: expected 14 items, got {len(items)}"
            seen = set()
            diffs = {"Hard": 0, "Medium": 0, "Easy": 0}
            for q in items:
                norm = _norm_text(q["text"])
                assert norm not in seen, f"{topic_key}: duplicate normalized text {q['text']}"
                seen.add(norm)
                opts = q["options"]
                idx = q["correct_option_index"]
                assert len(opts) == 4, f"{topic_key}: expected 4 options, got {opts}"
                assert len(set(opts)) == 4, f"{topic_key}: duplicate options in {opts} for {q['text']}"
                assert 0 <= idx < 4, f"{topic_key}: invalid idx {idx}"
                assert opts[idx] == q["correct_answer"], f"{topic_key}: correct_answer mismatch"
                assert q.get("explanation"), f"{topic_key}: missing explanation"
                diffs[q["difficulty"]] += 1
            assert diffs == {"Hard": 6, "Medium": 6, "Easy": 2}, f"{topic_key}: wrong diff counts {diffs}"
    print(f"PASS: All {len(TOPIC_GENERATORS)} math generator topics cleanly produced unique 4-option MCQs across 3 stress runs.")


def test_hybrid_db_flow():
    ensure_schema_columns()
    db = SessionLocal()
    created_q_ids = []
    temp_parent_id = None
    temp_student_id = None
    temp_result_id = None

    try:
        # Locate Class 08 -> Mathematics -> Squares and Cubes
        c8 = db.query(AcademicClass).filter(AcademicClass.name == "Class 08").first()
        assert c8 is not None, "Class 08 not found in local DB"
        math_subj = db.query(Subject).filter(Subject.class_id == c8.id, Subject.name.ilike("%math%")).first()
        assert math_subj is not None, "Mathematics subject not found in Class 08"
        ch = db.query(Chapter).filter(Chapter.subject_id == math_subj.id, Chapter.name.ilike("%Squares%")).first()
        assert ch is not None, "Squares and Cubes chapter not found"

        curated_baseline = db.query(Question).filter(
            Question.chapter_id == ch.id,
            Question.is_generated == False,
        ).count()

        # 1. Generate 70/30 deck
        deck = list_active_questions_by_chapter(db, ch.id, deck_size=20)
        assert len(deck) == 20, f"Expected 20-question deck, got {len(deck)}"
        gen_qs = [q for q in deck if q.is_generated]
        cur_qs = [q for q in deck if not q.is_generated]
        created_q_ids.extend([q.id for q in gen_qs])
        assert len(gen_qs) == 14, f"Expected 14 generated questions, got {len(gen_qs)}"
        assert len(cur_qs) == 6, f"Expected 6 curated questions, got {len(cur_qs)}"

        diff_counts = {"Hard": 0, "Medium": 0, "Easy": 0}
        for q in deck:
            diff_counts[q.difficulty] += 1
            parsed = QuestionRead.model_validate(q)
            assert parsed.is_generated == bool(q.is_generated)
        assert diff_counts == {"Hard": 8, "Medium": 8, "Easy": 4}, f"Unexpected difficulty split: {diff_counts}"

        # 2. Verify curated counts in curriculum views remain unpolluted
        curriculum = get_curriculum_for_class(db, c8.id)
        ch_entry = next(c for c in curriculum if c["chapter_id"] == ch.id)
        assert ch_entry["question_count"] == curated_baseline, (
            f"Curriculum count polluted: {ch_entry['question_count']} != {curated_baseline}"
        )

        tree = get_full_curriculum_tree(db)
        c8_tree = next(c for c in tree if c["id"] == c8.id)
        math_tree = next(s for s in c8_tree["subjects"] if s["id"] == math_subj.id)
        ch_tree = next(c for c in math_tree["chapters"] if c["id"] == ch.id)
        assert ch_tree["question_count"] == curated_baseline

        # 3. Verify Admin Question Bank hides generated questions by default & shows when requested
        default_admin = list_admin_questions(db, chapter_id=ch.id, include_generated=False)
        assert all(not item["is_generated"] for item in default_admin), "Admin default leaked generated rows"
        all_admin = list_admin_questions(db, chapter_id=ch.id, include_generated=True)
        assert len(all_admin) >= len(default_admin) + 14

        # 4. Verify non-math chapter still yields 100% curated
        eng_subj = db.query(Subject).filter(Subject.name.ilike("%english%")).first()
        if eng_subj:
            eng_ch = db.query(Chapter).filter(Chapter.subject_id == eng_subj.id).first()
            if eng_ch:
                eng_deck = list_active_questions_by_chapter(db, eng_ch.id, deck_size=10)
                assert all(not q.is_generated for q in eng_deck), "Non-math chapter should not generate questions"

        # 5. Create synthetic parent/student & verify answer check + exam submission + mastery + mistakes
        ts_tag = int(datetime.utcnow().timestamp() * 1000)
        parent = Parent(
            full_name="Test Math Parent",
            email=f"test_math_parent_{ts_tag}@example.com",
            hashed_password="not_a_real_hash",
            is_active=True,
            subscription_status="ACTIVE",
        )
        db.add(parent)
        db.commit()
        db.refresh(parent)
        temp_parent_id = parent.id

        student = Student(
            parent_id=parent.id,
            class_id=c8.id,
            name="Test Math Kid",
            username=f"test_math_kid_{ts_tag}",
            password_hash="not_a_real_hash",
        )
        db.add(student)
        db.commit()
        db.refresh(student)
        temp_student_id = student.id

        target_gen = gen_qs[0]
        wrong_gen = gen_qs[1]
        check_res = verify_flashcard_answer(
            db,
            AnswerCheckRequest(
                question_id=target_gen.id,
                selected_option_index=target_gen.correct_option_index,
            ),
        )
        assert check_res.is_correct is True

        wrong_idx = (wrong_gen.correct_option_index + 1) % 4
        submission = ExamSubmission(
            student_id=student.id,
            chapter_id=ch.id,
            total_duration_seconds=45,
            answers=[
                QuestionSubmissionItem(
                    question_id=target_gen.id,
                    selected_option_index=target_gen.correct_option_index,
                    time_spent_seconds=15,
                ),
                QuestionSubmissionItem(
                    question_id=wrong_gen.id,
                    selected_option_index=wrong_idx,
                    time_spent_seconds=15,
                ),
                QuestionSubmissionItem(
                    question_id=cur_qs[0].id,
                    selected_option_index=cur_qs[0].correct_option_index,
                    time_spent_seconds=15,
                ),
            ],
        )
        result = submit_exam_session(db, submission)
        temp_result_id = result["id"]
        assert result["percentage"] == 66.67

        report = get_student_progress_report(db, student.id)
        assert report["summary"]["total_tests_taken"] == 1
        assert report["summary"]["overall_avg_score"] == 66.7
        assert len(report["recent_activity"]) == 1

        mistakes = get_mistakes_deck_for_chapter(db, ch.id, student.id)
        assert any(q["id"] == wrong_gen.id and q["is_generated"] is True for q in mistakes["questions"]), (
            "Generated wrong answer missing from Practice My Mistakes"
        )

        # 6. Verify 24h stale pruning deletes unattempted >24h rows and preserves attempted >24h rows
        stale_unused = gen_qs[2]
        stale_used = target_gen
        stale_unused_id = stale_unused.id
        stale_used_id = stale_used.id
        old_ts = datetime.utcnow() - timedelta(hours=25)
        stale_unused.created_at = old_ts
        stale_used.created_at = old_ts
        db.commit()

        _prune_stale_generated_questions(db, max_age_hours=24)
        assert db.query(Question).filter(Question.id == stale_unused_id).first() is None, (
            "Unattempted generated question >24h should have been pruned"
        )
        assert db.query(Question).filter(Question.id == stale_used_id).first() is not None, (
            "Attempted generated question >24h must NOT be pruned"
        )
        print("PASS: Hybrid 70/30 DB deck, admin visibility, curriculum counts, exam grading, mistakes, and 24h pruning verified.")

    finally:
        if temp_result_id:
            db.query(TestAttemptItem).filter(TestAttemptItem.test_result_id == temp_result_id).delete(synchronize_session=False)
            db.query(TestResult).filter(TestResult.id == temp_result_id).delete(synchronize_session=False)
        if temp_student_id:
            db.query(Student).filter(Student.id == temp_student_id).delete(synchronize_session=False)
        if temp_parent_id:
            db.query(Parent).filter(Parent.id == temp_parent_id).delete(synchronize_session=False)
        if created_q_ids:
            db.query(Question).filter(Question.id.in_(created_q_ids)).delete(synchronize_session=False)
        db.commit()
        db.close()


if __name__ == "__main__":
    test_topic_matching()
    test_all_generators()
    test_hybrid_db_flow()
    print("ALL MATH GENERATOR TESTS PASSED!")
