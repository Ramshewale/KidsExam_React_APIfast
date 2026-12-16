from datetime import datetime
import enum
from database import Base
from sqlalchemy import JSON, Boolean, Column, DateTime, Enum, ForeignKey, Integer, String, Text, SmallInteger
from sqlalchemy.orm import relationship


# Controlled question lifecycle state (PRD Section 17 & 18)
class QuestionStatus(str, enum.Enum):
    DRAFT = "Draft"
    REVIEWED = "Reviewed"
    APPROVED = "Approved"
    ACTIVE = "Active"
    INACTIVE = "Inactive"


class QuestionType(str, enum.Enum):
    MCQ = "MCQ"
    TRUE_FALSE = "TRUE_FALSE"
    SINGLE_CORRECT = "SINGLE_CORRECT"
    FILL_BLANK = "FILL_BLANK"
    SENTENCE_ORDER = "SENTENCE_ORDER"
    MATCH_PAIRS = "MATCH_PAIRS"
    TYPED_WORD = "TYPED_WORD"


# Multiple-choice / interactive flashcard question linked directly to a Chapter (PRD Section 10, 14-16)
class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    chapter_id = Column(Integer, ForeignKey("chapters.id"), nullable=False)
    question_type = Column(String(30), default="MCQ", nullable=True)
    text = Column(Text, nullable=False, index=True)
    image_url = Column(String(500), nullable=True)
    options = Column(JSON, nullable=False)
    correct_answer = Column(String(255), nullable=True)
    correct_option_index = Column(SmallInteger, nullable=True, default=0)
    difficulty = Column(String(50), default="Medium")
    explanation = Column(Text, nullable=True)
    metadata_json = Column(JSON, nullable=True)
    is_generated = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=True)
    status = Column(Enum(QuestionStatus), default=QuestionStatus.ACTIVE, nullable=False)

    chapter = relationship("Chapter", back_populates="questions")