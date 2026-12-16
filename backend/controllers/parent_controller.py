from datetime import datetime, timedelta
import uuid
import os
from sqlalchemy.orm import Session
from fastapi import HTTPException
from models.user import Student, Parent
from models.academic import Subject, Chapter
from models.exam import TestResult
from models.language import VocabularyWord, StudentWordProgress


def get_student_progress_report(db: Session, student_id: int):
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")

    # 1. Fetch entire curriculum for the student's assigned class
    subjects = db.query(Subject).filter(Subject.class_id == student.class_id).all()

    # 2. Fetch all test results taken by this student
    results = (
        db.query(TestResult)
        .filter(TestResult.student_id == student_id)
        .order_by(TestResult.completed_at.asc())
        .all()
    )

    # Group test results by chapter_id
    results_by_chapter = {}
    for r in results:
        results_by_chapter.setdefault(r.chapter_id, []).append(r)

    total_study_seconds = sum(r.duration_seconds or 0 for r in results)
    total_tests_taken = len(results)
    overall_avg_score = (
        round(sum(r.percentage for r in results) / total_tests_taken, 1)
        if total_tests_taken > 0
        else 0
    )

    subject_reports = []
    high_priority_chapters = []

    for subj in subjects:
        subj_tests = []
        chapter_matrix = []

        for ch in subj.chapters:
            ch_tests = results_by_chapter.get(ch.id, [])
            attempts = len(ch_tests)

            if attempts > 0:
                latest_score = ch_tests[-1].percentage
                best_score = max(t.percentage for t in ch_tests)
                total_duration = sum(t.duration_seconds or 0 for t in ch_tests)
                total_q = sum(t.total_questions or 1 for t in ch_tests)
                avg_time_per_q = round(total_duration / total_q, 1) if total_q > 0 else 0
                last_active = ch_tests[-1].completed_at.strftime("%b %d, %Y")

                # Mastery Status
                if latest_score >= 80:
                    status = "Mastered"
                elif latest_score >= 55:
                    status = "In Progress"
                else:
                    status = "Needs Attention"

                # Focus recommendations
                if latest_score < 55 and avg_time_per_q > 45:
                    recommendation = "Concept Confusion (High time, low accuracy)"
                    high_priority_chapters.append({
                        "subject": subj.name,
                        "chapter": ch.name,
                        "latest_score": latest_score,
                        "reason": recommendation,
                    })
                elif latest_score < 55 and avg_time_per_q < 10:
                    recommendation = "Rushing / Guessing (Very fast pace)"
                    high_priority_chapters.append({
                        "subject": subj.name,
                        "chapter": ch.name,
                        "latest_score": latest_score,
                        "reason": recommendation,
                    })
                elif latest_score >= 80:
                    recommendation = "Ready for revision"
                else:
                    recommendation = "Needs more repetitions"

                subj_tests.extend(ch_tests)
            else:
                latest_score = None
                best_score = None
                avg_time_per_q = 0
                status = "Not Started"
                recommendation = "No practice recorded yet"
                last_active = "—"

            chapter_matrix.append({
                "chapter_id": ch.id,
                "chapter_name": ch.name,
                "attempts": attempts,
                "latest_score": latest_score,
                "best_score": best_score,
                "avg_time_per_question": avg_time_per_q,
                "status": status,
                "recommendation": recommendation,
                "last_active": last_active,
            })

        subj_attempts = len(subj_tests)
        subj_avg = (
            round(sum(t.percentage for t in subj_tests) / subj_attempts, 1)
            if subj_attempts > 0
            else 0
        )
        subj_time = sum(t.duration_seconds or 0 for t in subj_tests)

        subject_reports.append({
            "subject_id": subj.id,
            "subject_name": subj.name,
            "total_attempts": subj_attempts,
            "average_score": subj_avg,
            "time_invested_seconds": subj_time,
            "chapters_completed": sum(1 for c in chapter_matrix if c["attempts"] > 0),
            "total_chapters": len(subj.chapters),
            "chapters": chapter_matrix,
        })

    # Recent activity logs (last 5)
    recent_activity = [
        {
            "id": r.id,
            "chapter_name": r.chapter.name if r.chapter else "General Test",
            "score": r.score,
            "total_questions": r.total_questions,
            "percentage": r.percentage,
            "duration_seconds": r.duration_seconds or 0,
            "completed_at": r.completed_at.strftime("%b %d, %Y %I:%M %p"),
        }
        for r in reversed(results[-5:])
    ]

    # Language Studio Progress Summary
    lang_subjects = db.query(Subject).filter(Subject.category == "LANGUAGE", Subject.is_active == True).all()
    word_prog_map = {
        p.word_id: p
        for p in db.query(StudentWordProgress).filter(StudentWordProgress.student_id == student_id).all()
    }
    language_progress = []
    for lsubj in lang_subjects:
        l_chapter_ids = [c.id for c in lsubj.chapters if c.is_active]
        l_words = (
            db.query(VocabularyWord)
            .filter(VocabularyWord.chapter_id.in_(l_chapter_ids), VocabularyWord.status == "Active")
            .all()
            if l_chapter_ids
            else []
        )
        mastered_words = sum(1 for w in l_words if word_prog_map.get(w.id) and word_prog_map[w.id].mastery_level == "MASTERED")
        learning_words = sum(1 for w in l_words if word_prog_map.get(w.id) and word_prog_map[w.id].mastery_level in ("LEARNING", "FAMILIAR"))
        l_tests = [r for cid in l_chapter_ids for r in results_by_chapter.get(cid, [])]
        l_avg = round(sum(t.percentage for t in l_tests) / len(l_tests), 1) if l_tests else 0
        language_progress.append({
            "subject_id": lsubj.id,
            "subject_name": lsubj.name,
            "language_code": lsubj.language_code,
            "total_words": len(l_words),
            "mastered_words": mastered_words,
            "learning_words": learning_words,
            "quiz_attempts": len(l_tests),
            "quiz_avg_score": l_avg,
        })

    return {
        "student": {
            "id": student.id,
            "name": student.name,
            "class_name": student.academic_class.name if student.academic_class else "Class 10",
        },
        "summary": {
            "total_tests_taken": total_tests_taken,
            "overall_avg_score": overall_avg_score,
            "total_study_seconds": total_study_seconds,
            "focus_areas_count": len(high_priority_chapters),
        },
        "high_priority_focus": high_priority_chapters,
        "subjects": subject_reports,
        "language_progress": language_progress,
        "recent_activity": recent_activity,
    }


def get_parent_subscription_status(db: Session, parent_id: int):
    parent = db.query(Parent).filter(Parent.id == parent_id).first()
    if not parent:
        raise HTTPException(status_code=404, detail="Parent account not found.")

    now = datetime.utcnow()
    is_trial_active = bool(parent.trial_ends_at and parent.trial_ends_at > now)
    days_left = max(0, (parent.trial_ends_at - now).days) if is_trial_active else 0
    is_active = parent.subscription_status == "ACTIVE" or is_trial_active

    return {
        "parent_id": parent.id,
        "subscription_status": parent.subscription_status or ("TRIAL" if is_trial_active else "EXPIRED"),
        "subscription_plan": parent.subscription_plan or "Family Standard",
        "license_seats": parent.license_seats or 2,
        "active_students_count": len(parent.students),
        "available_seats": max(0, (parent.license_seats or 2) - len(parent.students)),
        "trial_ends_at": parent.trial_ends_at,
        "days_left_in_trial": days_left,
        "is_trial_active": is_trial_active,
        "has_active_access": is_active,
    }


def create_subscription_order(db: Session, parent_id: int, plan_type: str, seats: int):
    parent = db.query(Parent).filter(Parent.id == parent_id).first()
    if not parent:
        raise HTTPException(status_code=404, detail="Parent account not found.")

    seats = max(1, seats)
    if plan_type.upper() == "ANNUAL":
        per_seat_price = 1999  # INR
        plan_name = "Family Annual Plan"
    else:
        per_seat_price = 299   # INR
        plan_name = "Family Monthly Plan"

    total_amount_inr = per_seat_price * seats
    amount_in_paise = total_amount_inr * 100

    order_id = f"order_{uuid.uuid4().hex[:14]}"
    key_id = os.getenv("RAZORPAY_KEY_ID", "rzp_test_ReadyForExamKey")

    return {
        "order_id": order_id,
        "amount": amount_in_paise,
        "amount_inr": total_amount_inr,
        "currency": "INR",
        "key_id": key_id,
        "plan_name": plan_name,
        "plan_type": plan_type.upper(),
        "seats": seats,
        "parent_name": parent.full_name,
        "parent_email": parent.email,
        "parent_phone": parent.phone_number or "",
    }


def verify_subscription_payment(db: Session, parent_id: int, payload: dict):
    parent = db.query(Parent).filter(Parent.id == parent_id).first()
    if not parent:
        raise HTTPException(status_code=404, detail="Parent account not found.")

    seats = payload.get("seats", 2)
    plan_type = payload.get("plan_type", "MONTHLY").upper()

    parent.subscription_status = "ACTIVE"
    parent.license_seats = max(parent.license_seats or 2, seats)
    parent.subscription_plan = "Family Annual Plan" if plan_type == "ANNUAL" else "Family Monthly Plan"
    db.commit()
    db.refresh(parent)

    return {
        "success": True,
        "message": "Subscription activated successfully! All chapters unlocked.",
        "subscription_status": parent.subscription_status,
        "license_seats": parent.license_seats,
        "subscription_plan": parent.subscription_plan,
    }