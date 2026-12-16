from __future__ import annotations
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class VocabularyWordCreate(BaseModel):
    chapter_id: int
    word: str = Field(..., min_length=1)
    transliteration: Optional[str] = None
    meaning_en: str = Field(..., min_length=1)
    part_of_speech: Optional[str] = "noun"
    gender_or_article: Optional[str] = None
    plural_form: Optional[str] = None
    example_sentence: Optional[str] = None
    example_transliteration: Optional[str] = None
    example_translation: Optional[str] = None
    audio_lang: Optional[str] = None
    difficulty: str = Field(default="Easy")
    status: str = Field(default="Active")


class VocabularyWordUpdate(BaseModel):
    word: Optional[str] = None
    transliteration: Optional[str] = None
    meaning_en: Optional[str] = None
    part_of_speech: Optional[str] = None
    gender_or_article: Optional[str] = None
    plural_form: Optional[str] = None
    example_sentence: Optional[str] = None
    example_transliteration: Optional[str] = None
    example_translation: Optional[str] = None
    audio_lang: Optional[str] = None
    difficulty: Optional[str] = None
    status: Optional[str] = None


class VocabularyWordRead(BaseModel):
    id: int
    chapter_id: int
    word: str
    transliteration: Optional[str] = None
    meaning_en: str
    part_of_speech: Optional[str] = None
    gender_or_article: Optional[str] = None
    plural_form: Optional[str] = None
    example_sentence: Optional[str] = None
    example_transliteration: Optional[str] = None
    example_translation: Optional[str] = None
    audio_lang: Optional[str] = None
    difficulty: str
    status: str
    mastery_level: Optional[str] = "NEW"
    box: Optional[int] = 0
    next_review_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class WordReviewRequest(BaseModel):
    student_id: int
    knew_it: bool


class LessonContentUpdate(BaseModel):
    unit_type: Optional[str] = None
    lesson_content: Dict[str, Any]
