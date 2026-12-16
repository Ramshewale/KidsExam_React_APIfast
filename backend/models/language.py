from datetime import datetime
from database import Base
from sqlalchemy import Column, DateTime, ForeignKey, Integer, SmallInteger, String, Text, UniqueConstraint
from sqlalchemy.orm import backref, relationship


class VocabularyWord(Base):
    """Structured vocabulary item belonging to a Language Vocabulary chapter."""
    __tablename__ = "vocabulary_words"

    id = Column(Integer, primary_key=True, index=True)
    chapter_id = Column(Integer, ForeignKey("chapters.id", ondelete="CASCADE"), nullable=False, index=True)
    word = Column(String(200), nullable=False)
    transliteration = Column(String(200), nullable=True)
    meaning_en = Column(String(255), nullable=False)
    part_of_speech = Column(String(50), default="noun", nullable=True)
    gender_or_article = Column(String(50), nullable=True)
    plural_form = Column(String(200), nullable=True)
    example_sentence = Column(Text, nullable=True)
    example_transliteration = Column(Text, nullable=True)
    example_translation = Column(Text, nullable=True)
    audio_lang = Column(String(20), nullable=True)
    difficulty = Column(String(30), default="Easy", nullable=False)
    status = Column(String(30), default="Active", nullable=False)

    chapter = relationship("Chapter", backref=backref("vocabulary_words", cascade="all, delete-orphan"))
    progress_records = relationship("StudentWordProgress", back_populates="word", cascade="all, delete-orphan")


class StudentWordProgress(Base):
    """Per-student spaced-repetition (Leitner box) mastery tracking for vocabulary words."""
    __tablename__ = "student_word_progress"
    __table_args__ = (UniqueConstraint("student_id", "word_id", name="uq_student_word"),)

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    word_id = Column(Integer, ForeignKey("vocabulary_words.id", ondelete="CASCADE"), nullable=False, index=True)
    chapter_id = Column(Integer, ForeignKey("chapters.id", ondelete="CASCADE"), nullable=False, index=True)

    mastery_level = Column(String(30), default="NEW", nullable=False)  # NEW | LEARNING | FAMILIAR | MASTERED
    box = Column(SmallInteger, default=0, nullable=False)  # 0..4
    streak = Column(Integer, default=0, nullable=False)
    correct_count = Column(Integer, default=0, nullable=False)
    wrong_count = Column(Integer, default=0, nullable=False)
    last_reviewed_at = Column(DateTime, nullable=True)
    next_review_at = Column(DateTime, nullable=True)

    word = relationship("VocabularyWord", back_populates="progress_records")
