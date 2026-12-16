from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import HTTPException
from sqlalchemy.orm import Session

from models.academic import AcademicClass, Chapter, Subject
from models.language import StudentWordProgress, VocabularyWord
from models.question import Question, QuestionStatus
from models.user import Student
from controllers.exam_controller import is_student_subscription_active
from schemas.language_schemas import (
    LessonContentUpdate,
    VocabularyWordCreate,
    VocabularyWordUpdate,
    WordReviewRequest,
)


LANGUAGE_META = {
    "en": {"label": "English", "native_name": "English", "flag": "🇬🇧", "script": "Latin", "speech_lang": "en-US"},
    "de": {"label": "German", "native_name": "Deutsch", "flag": "🇩🇪", "script": "Latin", "speech_lang": "de-DE"},
    "hi": {"label": "Hindi", "native_name": "हिन्दी", "flag": "🇮🇳", "script": "Devanagari", "speech_lang": "hi-IN"},
    "mr": {"label": "Marathi", "native_name": "मराठी", "flag": "🇮🇳", "script": "Devanagari", "speech_lang": "mr-IN"},
}

LEITNER_INTERVAL_DAYS = {
    0: 0,
    1: 1,
    2: 3,
    3: 7,
    4: 14,
}


def _mastery_from_box(box: int) -> str:
    if box >= 4:
        return "MASTERED"
    if box >= 2:
        return "FAMILIAR"
    if box >= 1:
        return "LEARNING"
    return "NEW"


def get_or_create_language_studio_class(db: Session) -> AcademicClass:
    """Global container class for open-access Language Studio subjects."""
    cls = db.query(AcademicClass).filter(AcademicClass.name == "Language Studio").first()
    if not cls:
        cls = AcademicClass(name="Language Studio", board="Global", is_active=True)
        db.add(cls)
        db.commit()
        db.refresh(cls)
    return cls


def get_language_catalog(db: Session, student_id: Optional[int] = None):
    """Return all Language Studio tracks, units (Vocabulary & Grammar), and per-student mastery stats."""
    subjects = (
        db.query(Subject)
        .filter(Subject.category == "LANGUAGE", Subject.is_active == True)
        .order_by(Subject.id.asc())
        .all()
    )

    has_active_access = is_student_subscription_active(db, student_id)
    now = datetime.utcnow()

    # Load all student word progress in one query if student_id provided
    progress_by_word = {}
    if student_id:
        for p in db.query(StudentWordProgress).filter(StudentWordProgress.student_id == student_id).all():
            progress_by_word[p.word_id] = p

    catalog = []
    for subj in subjects:
        code = (subj.language_code or "en").lower()
        meta = LANGUAGE_META.get(code, {
            "label": subj.name,
            "native_name": subj.name,
            "flag": "🌍",
            "script": "Latin",
            "speech_lang": "en-US",
        })

        sorted_chapters = sorted(
            [c for c in subj.chapters if c.is_active],
            key=lambda c: c.id
        )

        units = []
        total_words_in_subject = 0
        mastered_words_in_subject = 0
        due_words_in_subject = 0

        for idx, ch in enumerate(sorted_chapters):
            active_words = (
                db.query(VocabularyWord)
                .filter(VocabularyWord.chapter_id == ch.id, VocabularyWord.status == "Active")
                .all()
            )
            active_q_count = (
                db.query(Question)
                .filter(Question.chapter_id == ch.id, Question.status == QuestionStatus.ACTIVE)
                .count()
            )

            mastered_count = 0
            due_count = 0
            for w in active_words:
                prog = progress_by_word.get(w.id)
                if prog and prog.mastery_level == "MASTERED":
                    mastered_count += 1
                if prog and prog.next_review_at and prog.next_review_at <= now:
                    due_count += 1
                elif not prog and student_id:
                    # Unseen words aren't "due" until studied, or we count studied words due
                    pass

            total_words_in_subject += len(active_words)
            mastered_words_in_subject += mastered_count
            due_words_in_subject += due_count

            is_sample = (idx == 0)
            is_locked = (not has_active_access) and (not is_sample)

            units.append({
                "chapter_id": ch.id,
                "chapter_name": ch.name,
                "unit_type": ch.unit_type or "VOCABULARY",
                "has_lesson": bool(ch.lesson_content),
                "word_count": len(active_words),
                "mastered_count": mastered_count,
                "due_count": due_count,
                "question_count": active_q_count,
                "is_sample": is_sample,
                "is_locked": is_locked,
            })

        catalog.append({
            "subject_id": subj.id,
            "subject_name": subj.name,
            "language_code": code,
            "language_name": meta["label"],
            "native_name": meta["native_name"],
            "flag": meta["flag"],
            "script": meta["script"],
            "speech_lang": meta["speech_lang"],
            "proficiency_level": subj.proficiency_level or "Beginner (A1)",
            "total_words": total_words_in_subject,
            "mastered_words": mastered_words_in_subject,
            "due_words": due_words_in_subject,
            "units": units,
        })

    return catalog


def get_chapter_learn_payload(db: Session, chapter_id: int, student_id: Optional[int] = None):
    """Fetch study materials for a language chapter (vocabulary flashcards + optional grammar mini-lesson)."""
    ch = db.query(Chapter).filter(Chapter.id == chapter_id).first()
    if not ch:
        raise HTTPException(status_code=404, detail="Chapter not found.")

    subj = ch.subject
    if student_id and not is_student_subscription_active(db, student_id) and subj:
        sorted_chapters = sorted([c for c in subj.chapters if c.is_active], key=lambda c: c.id)
        if sorted_chapters and sorted_chapters[0].id != ch.id:
            raise HTTPException(
                status_code=403,
                detail="This language unit requires an active family plan. Ask your parent to unlock all units."
            )

    words = (
        db.query(VocabularyWord)
        .filter(VocabularyWord.chapter_id == chapter_id, VocabularyWord.status == "Active")
        .order_by(VocabularyWord.id.asc())
        .all()
    )

    progress_map = {}
    if student_id:
        for p in db.query(StudentWordProgress).filter(
            StudentWordProgress.student_id == student_id,
            StudentWordProgress.chapter_id == chapter_id,
        ).all():
            progress_map[p.word_id] = p

    code = (subj.language_code if subj and subj.language_code else "en").lower()
    meta = LANGUAGE_META.get(code, LANGUAGE_META["en"])

    word_items = []
    for w in words:
        prog = progress_map.get(w.id)
        word_items.append({
            "id": w.id,
            "chapter_id": w.chapter_id,
            "word": w.word,
            "transliteration": w.transliteration,
            "meaning_en": w.meaning_en,
            "part_of_speech": w.part_of_speech,
            "gender_or_article": w.gender_or_article,
            "plural_form": w.plural_form,
            "example_sentence": w.example_sentence,
            "example_transliteration": w.example_transliteration,
            "example_translation": w.example_translation,
            "audio_lang": w.audio_lang or meta["speech_lang"],
            "difficulty": w.difficulty,
            "status": w.status,
            "mastery_level": prog.mastery_level if prog else "NEW",
            "box": prog.box if prog else 0,
            "next_review_at": prog.next_review_at if prog else None,
        })

    q_count = (
        db.query(Question)
        .filter(Question.chapter_id == chapter_id, Question.status == QuestionStatus.ACTIVE)
        .count()
    )

    return {
        "chapter_id": ch.id,
        "chapter_name": ch.name,
        "unit_type": ch.unit_type or "VOCABULARY",
        "subject_id": subj.id if subj else None,
        "subject_name": subj.name if subj else "",
        "language_code": code,
        "language_name": meta["label"],
        "native_name": meta["native_name"],
        "flag": meta["flag"],
        "script": meta["script"],
        "speech_lang": meta["speech_lang"],
        "lesson_content": ch.lesson_content,
        "words": word_items,
        "question_count": q_count,
    }


def record_word_review(db: Session, word_id: int, payload: WordReviewRequest):
    """Update spaced-repetition Leitner box for a student's vocabulary word."""
    word = db.query(VocabularyWord).filter(VocabularyWord.id == word_id).first()
    if not word:
        raise HTTPException(status_code=404, detail="Vocabulary word not found.")

    student = db.query(Student).filter(Student.id == payload.student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")

    prog = (
        db.query(StudentWordProgress)
        .filter(
            StudentWordProgress.student_id == payload.student_id,
            StudentWordProgress.word_id == word_id,
        )
        .first()
    )
    now = datetime.utcnow()

    if not prog:
        prog = StudentWordProgress(
            student_id=payload.student_id,
            word_id=word_id,
            chapter_id=word.chapter_id,
            box=0,
            streak=0,
            correct_count=0,
            wrong_count=0,
            mastery_level="NEW",
        )
        db.add(prog)

    if payload.knew_it:
        prog.box = min(4, (prog.box or 0) + 1)
        prog.streak = (prog.streak or 0) + 1
        prog.correct_count = (prog.correct_count or 0) + 1
    else:
        prog.box = max(1, 1 if prog.box == 0 else prog.box - 1)
        prog.streak = 0
        prog.wrong_count = (prog.wrong_count or 0) + 1

    prog.mastery_level = _mastery_from_box(prog.box)
    prog.last_reviewed_at = now
    interval_days = LEITNER_INTERVAL_DAYS.get(prog.box, 1)
    prog.next_review_at = now + timedelta(days=interval_days)

    # Update student habit streak
    if not student.last_active_date:
        student.streak_days = 1
        student.last_active_date = now
    else:
        days_diff = (now.date() - student.last_active_date.date()).days
        if days_diff == 1:
            student.streak_days = (student.streak_days or 0) + 1
            student.last_active_date = now
        elif days_diff > 1:
            student.streak_days = 1
            student.last_active_date = now
        else:
            student.last_active_date = now

    db.commit()
    db.refresh(prog)

    return {
        "word_id": word_id,
        "mastery_level": prog.mastery_level,
        "box": prog.box,
        "streak": prog.streak,
        "next_review_at": prog.next_review_at,
    }


def get_due_review_words(db: Session, student_id: int, language_code: Optional[str] = None, limit: int = 20):
    """Return words due for spaced-repetition review (plus up to limit words needing practice)."""
    now = datetime.utcnow()
    query = (
        db.query(StudentWordProgress, VocabularyWord, Chapter, Subject)
        .join(VocabularyWord, StudentWordProgress.word_id == VocabularyWord.id)
        .join(Chapter, VocabularyWord.chapter_id == Chapter.id)
        .join(Subject, Chapter.subject_id == Subject.id)
        .filter(
            StudentWordProgress.student_id == student_id,
            VocabularyWord.status == "Active",
            Subject.category == "LANGUAGE",
        )
    )
    if language_code:
        query = query.filter(Subject.language_code == language_code.lower())

    rows = query.order_by(StudentWordProgress.next_review_at.asc()).all()

    due_items = []
    fallback_items = []
    for prog, w, ch, subj in rows:
        code = (subj.language_code or "en").lower()
        meta = LANGUAGE_META.get(code, LANGUAGE_META["en"])
        item = {
            "id": w.id,
            "chapter_id": w.chapter_id,
            "chapter_name": ch.name,
            "language_code": code,
            "language_name": meta["label"],
            "word": w.word,
            "transliteration": w.transliteration,
            "meaning_en": w.meaning_en,
            "part_of_speech": w.part_of_speech,
            "gender_or_article": w.gender_or_article,
            "plural_form": w.plural_form,
            "example_sentence": w.example_sentence,
            "example_transliteration": w.example_transliteration,
            "example_translation": w.example_translation,
            "audio_lang": w.audio_lang or meta["speech_lang"],
            "difficulty": w.difficulty,
            "status": w.status,
            "mastery_level": prog.mastery_level,
            "box": prog.box,
            "next_review_at": prog.next_review_at,
        }
        if (prog.next_review_at and prog.next_review_at <= now) or prog.mastery_level != "MASTERED":
            due_items.append(item)
        else:
            fallback_items.append(item)

    combined = (due_items + fallback_items)[:limit]
    return combined


# --- Admin Vocabulary & Lesson CRUD ---
def list_chapter_words_admin(db: Session, chapter_id: int):
    return (
        db.query(VocabularyWord)
        .filter(VocabularyWord.chapter_id == chapter_id)
        .order_by(VocabularyWord.id.asc())
        .all()
    )


def create_vocabulary_word_admin(db: Session, payload: VocabularyWordCreate):
    ch = db.query(Chapter).filter(Chapter.id == payload.chapter_id).first()
    if not ch:
        raise HTTPException(status_code=404, detail="Chapter not found.")

    word_obj = VocabularyWord(**payload.model_dump())
    db.add(word_obj)
    db.commit()
    db.refresh(word_obj)
    return word_obj


def update_vocabulary_word_admin(db: Session, word_id: int, payload: VocabularyWordUpdate):
    word_obj = db.query(VocabularyWord).filter(VocabularyWord.id == word_id).first()
    if not word_obj:
        raise HTTPException(status_code=404, detail="Vocabulary word not found.")

    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(word_obj, field, val)
    db.commit()
    db.refresh(word_obj)
    return word_obj


def delete_vocabulary_word_admin(db: Session, word_id: int):
    word_obj = db.query(VocabularyWord).filter(VocabularyWord.id == word_id).first()
    if not word_obj:
        raise HTTPException(status_code=404, detail="Vocabulary word not found.")
    db.delete(word_obj)
    db.commit()
    return {"message": f"Deleted word {word_id}"}


def bulk_create_vocabulary_words_admin(db: Session, chapter_id: int, words_data: List[dict]):
    ch = db.query(Chapter).filter(Chapter.id == chapter_id).first()
    if not ch:
        raise HTTPException(status_code=404, detail="Chapter not found.")

    existing = {
        w.word.strip().lower()
        for w in db.query(VocabularyWord).filter(VocabularyWord.chapter_id == chapter_id).all()
    }
    created = 0
    skipped = 0
    for item in words_data:
        word_text = str(item.get("word", "")).strip()
        meaning_en = str(item.get("meaning_en", "")).strip()
        if not word_text or not meaning_en:
            continue
        if word_text.lower() in existing:
            skipped += 1
            continue
        existing.add(word_text.lower())

        obj = VocabularyWord(
            chapter_id=chapter_id,
            word=word_text,
            transliteration=item.get("transliteration") or None,
            meaning_en=meaning_en,
            part_of_speech=item.get("part_of_speech") or "noun",
            gender_or_article=item.get("gender_or_article") or None,
            plural_form=item.get("plural_form") or None,
            example_sentence=item.get("example_sentence") or None,
            example_transliteration=item.get("example_transliteration") or None,
            example_translation=item.get("example_translation") or None,
            audio_lang=item.get("audio_lang") or None,
            difficulty=item.get("difficulty") or "Easy",
            status=item.get("status") or "Active",
        )
        db.add(obj)
        created += 1

    db.commit()
    return {"created_count": created, "skipped_count": skipped}


def update_chapter_lesson_admin(db: Session, chapter_id: int, payload: LessonContentUpdate):
    ch = db.query(Chapter).filter(Chapter.id == chapter_id).first()
    if not ch:
        raise HTTPException(status_code=404, detail="Chapter not found.")
    if payload.unit_type:
        ch.unit_type = payload.unit_type
    ch.lesson_content = payload.lesson_content
    db.commit()
    db.refresh(ch)
    return {"id": ch.id, "name": ch.name, "unit_type": ch.unit_type, "lesson_content": ch.lesson_content}
