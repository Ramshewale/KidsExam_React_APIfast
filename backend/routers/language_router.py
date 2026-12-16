import csv
import io
import json
from typing import List, Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from database import get_db
from controllers.language_controller import (
    bulk_create_vocabulary_words_admin,
    create_vocabulary_word_admin,
    delete_vocabulary_word_admin,
    get_chapter_learn_payload,
    get_due_review_words,
    get_language_catalog,
    list_chapter_words_admin,
    record_word_review,
    update_chapter_lesson_admin,
    update_vocabulary_word_admin,
)
from schemas.language_schemas import (
    LessonContentUpdate,
    VocabularyWordCreate,
    VocabularyWordRead,
    VocabularyWordUpdate,
    WordReviewRequest,
)
from seed_languages import seed_language_curriculum

router = APIRouter(tags=["Language Studio"])


# --- Student Language Studio Endpoints ---
@router.get("/api/languages/catalog")
def fetch_language_catalog(student_id: Optional[int] = Query(None), db: Session = Depends(get_db)):
    return get_language_catalog(db, student_id=student_id)


@router.get("/api/languages/chapters/{chapter_id}/learn")
def fetch_chapter_learn(
    chapter_id: int,
    student_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
):
    return get_chapter_learn_payload(db, chapter_id, student_id=student_id)


@router.post("/api/languages/words/{word_id}/review")
def submit_word_review(
    word_id: int,
    payload: WordReviewRequest,
    db: Session = Depends(get_db),
):
    return record_word_review(db, word_id, payload)


@router.get("/api/languages/reviews/due")
def fetch_due_words(
    student_id: int = Query(...),
    language_code: Optional[str] = Query(None),
    limit: int = Query(20, ge=1, le=50),
    db: Session = Depends(get_db),
):
    return get_due_review_words(db, student_id=student_id, language_code=language_code, limit=limit)


# --- Admin Language Content Endpoints ---
@router.get("/api/admin/languages/chapters/{chapter_id}/words", response_model=List[VocabularyWordRead])
def admin_list_words(chapter_id: int, db: Session = Depends(get_db)):
    return list_chapter_words_admin(db, chapter_id)


@router.post("/api/admin/languages/words", response_model=VocabularyWordRead)
def admin_create_word(payload: VocabularyWordCreate, db: Session = Depends(get_db)):
    return create_vocabulary_word_admin(db, payload)


@router.put("/api/admin/languages/words/{word_id}", response_model=VocabularyWordRead)
def admin_update_word(word_id: int, payload: VocabularyWordUpdate, db: Session = Depends(get_db)):
    return update_vocabulary_word_admin(db, word_id, payload)


@router.delete("/api/admin/languages/words/{word_id}")
def admin_delete_word(word_id: int, db: Session = Depends(get_db)):
    return delete_vocabulary_word_admin(db, word_id)


@router.post("/api/admin/languages/chapters/{chapter_id}/words/bulk-upload")
async def admin_bulk_upload_words(
    chapter_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    contents = await file.read()
    filename = (file.filename or "").lower()
    words_data = []

    if filename.endswith(".json"):
        try:
            data = json.loads(contents.decode("utf-8"))
            if not isinstance(data, list):
                raise HTTPException(status_code=400, detail="JSON root must be an array of words.")
            words_data = data
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid JSON format: {e}")
    elif filename.endswith(".csv"):
        try:
            reader = csv.DictReader(io.StringIO(contents.decode("utf-8")))
            for row in reader:
                words_data.append({k: (v.strip() if isinstance(v, str) else v) for k, v in row.items()})
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid CSV format: {e}")
    else:
        raise HTTPException(status_code=400, detail="Only .csv and .json files are supported.")

    return bulk_create_vocabulary_words_admin(db, chapter_id, words_data)


@router.put("/api/admin/languages/chapters/{chapter_id}/lesson")
def admin_update_lesson(
    chapter_id: int,
    payload: LessonContentUpdate,
    db: Session = Depends(get_db),
):
    return update_chapter_lesson_admin(db, chapter_id, payload)


@router.post("/api/admin/languages/seed-starter")
def admin_seed_starter_languages():
    """Idempotently seed English, German, Hindi, and Marathi starter tracks."""
    seed_language_curriculum()
    return {"message": "Language Studio starter curriculum seeded for English, German, Hindi, and Marathi."}
