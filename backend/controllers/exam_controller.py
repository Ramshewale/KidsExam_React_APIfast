import random
from datetime import datetime
from typing import Optional
from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.sql.expression import func

from models.academic import Chapter, Subject, AcademicClass
from models.exam import TestResult, TestAttemptItem
from models.question import Question, QuestionStatus
from models.user import Student
from schemas.exam_schemas import (
    AnswerCheckRequest,
    AnswerCheckResponse,
    FinalizeSessionRequest,
    ExamSubmission,
)


# Fetch all chapters for a given subject
def list_chapters_by_subject(db: Session, subject_id: int):
    return db.query(Chapter).filter(Chapter.subject_id == subject_id).all()


def is_student_subscription_active(db: Session, student_id: Optional[int] = None) -> bool:
    """Checks whether the student has active access (active subscription or valid trial)."""
    if not student_id:
        return True
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student or not student.parent:
        return True
    parent = student.parent
    if not parent.is_active:
        return False
    if parent.subscription_status == "ACTIVE":
        return True
    if parent.trial_ends_at and parent.trial_ends_at > datetime.utcnow():
        return True
    return False


# Retrieve active questions for a chapter: 20-question randomized deck (40% Hard, 40% Medium, 20% Easy)
def list_active_questions_by_chapter(db: Session, chapter_id: int, deck_size: int = 20, student_id: Optional[int] = None):
    # Enforce soft paywall: locked chapters cannot be queried
    if student_id and not is_student_subscription_active(db, student_id):
        target_ch = db.query(Chapter).filter(Chapter.id == chapter_id).first()
        if target_ch:
            first_ch = db.query(Chapter).filter(Chapter.subject_id == target_ch.subject_id).order_by(Chapter.id.asc()).first()
            if first_ch and first_ch.id != target_ch.id:
                raise HTTPException(
                    status_code=403,
                    detail="This chapter requires an active family plan. Please ask your parent to subscribe to unlock all chapters."
                )
    hard_target = int(deck_size * 0.40)     # 8
    medium_target = int(deck_size * 0.40)   # 8
    easy_target = deck_size - (hard_target + medium_target)  # 4

    def get_random_by_difficulty(diff_label: str, limit_count: int):
        return (
            db.query(Question)
            .filter(
                Question.chapter_id == chapter_id,
                Question.status == QuestionStatus.ACTIVE,
                func.lower(Question.difficulty) == diff_label.lower(),
            )
            .order_by(func.random())
            .limit(limit_count)
            .all()
        )

    hard_questions = get_random_by_difficulty("Hard", hard_target)
    medium_questions = get_random_by_difficulty("Medium", medium_target)
    easy_questions = get_random_by_difficulty("Easy", easy_target)

    selected = hard_questions + medium_questions + easy_questions
    selected_ids = {q.id for q in selected}

    # Fallback fill: If any bucket fell short, top up with remaining active questions
    if len(selected) < deck_size:
        shortfall = deck_size - len(selected)
        fallback_query = (
            db.query(Question)
            .filter(
                Question.chapter_id == chapter_id,
                Question.status == QuestionStatus.ACTIVE,
            )
        )
        if selected_ids:
            fallback_query = fallback_query.filter(Question.id.not_in(selected_ids))

        fallback_questions = fallback_query.order_by(func.random()).limit(shortfall).all()
        selected.extend(fallback_questions)

    # Shuffle combined set so difficulties are interspersed
    random.shuffle(selected)
    return selected


def _evaluate_question_answer(q: Question, selected_option_index: Optional[int], selected_answer: Optional[str]) -> bool:
    """Evaluate MCQ, Fill-in-Blank, Sentence-Order, Match-Pairs, or Typed-Word responses uniformly."""
    q_type = (q.question_type or "MCQ").upper()
    meta = q.metadata_json or {}

    if q_type == "TYPED_WORD":
        if not selected_answer:
            return False
        submitted = " ".join(selected_answer.strip().lower().split())
        accepted = meta.get("accepted_answers") or ([q.correct_answer] if q.correct_answer else [])
        normalized_accepted = {" ".join(str(a).strip().lower().split()) for a in accepted}
        return submitted in normalized_accepted

    if q_type in ("SENTENCE_ORDER", "MATCH_PAIRS"):
        if not selected_answer or not q.correct_answer:
            return False
        submitted = " ".join(selected_answer.strip().split())
        expected = " ".join(q.correct_answer.strip().split())
        return submitted == expected

    # Classic index-based or text-based MCQ / FILL_BLANK / TRUE_FALSE
    if selected_option_index is not None and q.correct_option_index is not None:
        return selected_option_index == q.correct_option_index
    if selected_answer and q.correct_answer:
        return selected_answer.strip() == q.correct_answer.strip()
    return False


# Perform instant evaluation of a flashcard answer (PRD Section 6, Obj 4)
def verify_flashcard_answer(db: Session, payload: AnswerCheckRequest):
    question = db.query(Question).filter(Question.id == payload.question_id).first()
    if not question:
        return AnswerCheckResponse(
            is_correct=False,
            correct_option_index=None,
            correct_answer="",
            explanation=None,
        )

    is_correct = _evaluate_question_answer(question, payload.selected_option_index, payload.selected_option)

    return AnswerCheckResponse(
        is_correct=is_correct,
        correct_option_index=question.correct_option_index,
        correct_answer=question.correct_answer or "",
        explanation=question.explanation,
    )


# Finalize test session and commit permanent metrics
def record_test_session(db: Session, payload: FinalizeSessionRequest):
    total = payload.total_questions if payload.total_questions > 0 else 1
    percentage = round((payload.score / total) * 100, 2)

    result = TestResult(
        student_name=payload.student_name,
        chapter_id=payload.chapter_id,
        score=payload.score,
        total_questions=payload.total_questions,
        percentage=percentage,
    )
    db.add(result)
    db.commit()
    db.refresh(result)
    return {"percentage": percentage, "score": payload.score}


# Process entire submitted practice deck and generate item-by-item breakdown
def submit_exam_session(db: Session, payload: ExamSubmission):
    total = len(payload.answers)
    score = 0
    breakdown = []

    for ans in payload.answers:
        q = db.query(Question).filter(Question.id == ans.question_id).first()
        is_correct = False
        correct_answer = q.correct_answer if q else ""
        correct_index = q.correct_option_index if q else None
        explanation = q.explanation if q else None

        if q:
            is_correct = _evaluate_question_answer(q, ans.selected_option_index, ans.selected_answer)

        if is_correct:
            score += 1

        breakdown.append({
            "question_id": ans.question_id,
            "question_text": q.text if q else "",
            "selected_option_index": ans.selected_option_index,
            "selected_answer": ans.selected_answer,
            "correct_option_index": correct_index,
            "correct_answer": correct_answer,
            "is_correct": is_correct,
            "explanation": explanation,
            "time_spent_seconds": ans.time_spent_seconds or 0,
        })

    percentage = round((score / total) * 100, 2) if total > 0 else 0.0

    student_obj = db.query(Student).filter(Student.id == payload.student_id).first()
    resolved_name = student_obj.name if student_obj else f"Student #{payload.student_id}"

    result_record = TestResult(
        student_id=payload.student_id,
        student_name=resolved_name,
        chapter_id=payload.chapter_id,
        score=score,
        total_questions=total,
        percentage=percentage,
        duration_seconds=payload.total_duration_seconds or 0,
    )
    db.add(result_record)
    db.commit()
    db.refresh(result_record)

    # Persist individual question attempts for historical review & targeted mistake practice
    for item_data in breakdown:
        attempt_item = TestAttemptItem(
            test_result_id=result_record.id,
            question_id=item_data["question_id"],
            selected_option_index=item_data["selected_option_index"],
            selected_answer=item_data["selected_answer"],
            is_correct=item_data["is_correct"],
            time_spent_seconds=item_data["time_spent_seconds"],
        )
        db.add(attempt_item)

    # Update student practice streak
    if student_obj:
        now = datetime.utcnow()
        if not student_obj.last_active_date:
            student_obj.streak_days = 1
            student_obj.last_active_date = now
        else:
            days_diff = (now.date() - student_obj.last_active_date.date()).days
            if days_diff == 1:
                student_obj.streak_days = (student_obj.streak_days or 0) + 1
                student_obj.last_active_date = now
            elif days_diff > 1:
                student_obj.streak_days = 1
                student_obj.last_active_date = now
            elif days_diff == 0:
                student_obj.last_active_date = now

    db.commit()

    return {
        "id": result_record.id,
        "score": score,
        "total_questions": total,
        "percentage": percentage,
        "duration_seconds": payload.total_duration_seconds or 0,
        "breakdown": breakdown,
    }


# Retrieve recent test results for the student dashboard (PRD Section 13)
def get_student_history(db: Session, student_name: str):
    query = db.query(TestResult)
    ident = student_name.strip()

    if ident.isdigit():
        ident_id = int(ident)
        query = query.filter((TestResult.student_id == ident_id) | (TestResult.student_name == ident))
    else:
        student_match = db.query(Student).filter(
            (Student.name == ident) | (Student.username == ident.lower())
        ).first()
        if student_match:
            query = query.filter(
                (TestResult.student_id == student_match.id) | 
                (TestResult.student_name == ident) |
                (TestResult.student_name == f"Student #{student_match.id}")
            )
        else:
            query = query.filter(TestResult.student_name == ident)

    results = (
        query.order_by(TestResult.completed_at.desc())
        .limit(10)
        .all()
    )
    history = []
    for r in results:
        history.append(
            {
                "id": r.id,
                "chapter_name": r.chapter.name if r.chapter else "General Test",
                "score": r.score,
                "total_questions": r.total_questions,
                "percentage": r.percentage,
                "completed_at": r.completed_at,
            }
        )
    return history


def get_curriculum_for_class(db: Session, class_id: int, student_id: Optional[int] = None):
    subjects = (
        db.query(Subject)
        .filter(Subject.class_id == class_id, Subject.category != "LANGUAGE")
        .all()
    )
    has_active_access = is_student_subscription_active(db, student_id)

    deck_list = []
    for subj in subjects:
        # Sort chapters consistently by id
        sorted_chapters = sorted(subj.chapters, key=lambda c: c.id)
        for idx, ch in enumerate(sorted_chapters):
            q_count = db.query(Question).filter(
                Question.chapter_id == ch.id,
                Question.status == QuestionStatus.ACTIVE
            ).count()

            is_sample = (idx == 0)  # First chapter in each subject is the free preview / sample deck
            is_locked = (not has_active_access) and (not is_sample)

            deck_list.append({
                "chapter_id": ch.id,
                "chapter_name": ch.name,
                "subject_id": subj.id,
                "subject_name": subj.name,
                "question_count": q_count,
                "is_sample": is_sample,
                "is_locked": is_locked,
            })

    return deck_list


def get_test_result_review(db: Session, result_id: int):
    result = db.query(TestResult).filter(TestResult.id == result_id).first()
    if not result:
        raise HTTPException(status_code=404, detail="Test session result not found.")

    items_list = []
    for item in result.attempt_items:
        q = item.question
        items_list.append({
            "question_id": item.question_id,
            "question_text": q.text if q else "",
            "question_type": q.question_type if q else "MCQ",
            "image_url": q.image_url if q else None,
            "options": q.options if q else [],
            "selected_option_index": item.selected_option_index,
            "selected_answer": item.selected_answer,
            "correct_option_index": q.correct_option_index if q else None,
            "correct_answer": q.correct_answer if q else "",
            "is_correct": item.is_correct,
            "explanation": q.explanation if q else None,
            "time_spent_seconds": item.time_spent_seconds,
        })

    return {
        "id": result.id,
        "student_id": result.student_id,
        "student_name": result.student_name,
        "chapter_id": result.chapter_id,
        "chapter_name": result.chapter.name if result.chapter else "General Deck",
        "subject_name": result.chapter.subject.name if (result.chapter and result.chapter.subject) else "",
        "score": result.score,
        "total_questions": result.total_questions,
        "percentage": result.percentage,
        "duration_seconds": result.duration_seconds or 0,
        "completed_at": result.completed_at,
        "breakdown": items_list,
    }


def get_mistakes_deck_for_chapter(db: Session, chapter_id: int, student_id: int):
    # Find the latest test result for this student in this chapter
    latest_result = (
        db.query(TestResult)
        .filter(TestResult.student_id == student_id, TestResult.chapter_id == chapter_id)
        .order_by(TestResult.completed_at.desc())
        .first()
    )
    if not latest_result:
        raise HTTPException(status_code=404, detail="No prior practice attempts found for this chapter.")

    # Find the attempt items answered incorrectly
    missed_items = (
        db.query(TestAttemptItem)
        .filter(
            TestAttemptItem.test_result_id == latest_result.id,
            TestAttemptItem.is_correct == False
        )
        .all()
    )

    if not missed_items:
        return {
            "message": "Congratulations! You answered all questions correctly in your last attempt. No mistakes to practice!",
            "mistake_count": 0,
            "questions": [],
        }

    missed_q_ids = [item.question_id for item in missed_items]
    questions = db.query(Question).filter(Question.id.in_(missed_q_ids)).all()
    random.shuffle(questions)

    # Format questions cleanly
    formatted_questions = [
        {
            "id": q.id,
            "chapter_id": q.chapter_id,
            "question_type": q.question_type or "MCQ",
            "image_url": q.image_url,
            "text": q.text,
            "options": q.options,
            "correct_option_index": q.correct_option_index,
            "correct_answer": q.correct_answer,
            "difficulty": q.difficulty,
            "explanation": q.explanation,
        }
        for q in questions
    ]

    return {
        "message": f"Found {len(questions)} missed questions to re-practice.",
        "mistake_count": len(questions),
        "questions": formatted_questions,
    }