from datetime import datetime
from database import Base
from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Boolean, SmallInteger
from sqlalchemy.orm import relationship


class TestResult(Base):
    __tablename__ = "test_results"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=True)
    student_name = Column(String(100), nullable=True)
    chapter_id = Column(Integer, ForeignKey("chapters.id"), nullable=False)
    score = Column(Integer, nullable=False)
    total_questions = Column(Integer, nullable=False)
    percentage = Column(Float, nullable=False)
    duration_seconds = Column(Integer, default=0)  # Total deck duration in seconds
    completed_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    chapter = relationship("Chapter")
    student = relationship("Student", back_populates="test_results")
    attempt_items = relationship("TestAttemptItem", back_populates="test_result", cascade="all, delete-orphan")


class TestAttemptItem(Base):
    __tablename__ = "test_attempt_items"

    id = Column(Integer, primary_key=True, index=True)
    test_result_id = Column(Integer, ForeignKey("test_results.id", ondelete="CASCADE"), nullable=False, index=True)
    question_id = Column(Integer, ForeignKey("questions.id", ondelete="CASCADE"), nullable=False, index=True)
    selected_option_index = Column(SmallInteger, nullable=True)
    selected_answer = Column(String(255), nullable=True)
    is_correct = Column(Boolean, nullable=False)
    time_spent_seconds = Column(Integer, default=0)

    # Relationships
    test_result = relationship("TestResult", back_populates="attempt_items")
    question = relationship("Question")