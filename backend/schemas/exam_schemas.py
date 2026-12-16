from __future__ import annotations
from datetime import datetime
from typing import Any, Dict, List, Optional
import enum
from pydantic import BaseModel, Field


# Question status enum matching the database model
class QuestionStatusEnum(str, enum.Enum):
    DRAFT = "Draft"
    REVIEWED = "Reviewed"
    APPROVED = "Approved"
    ACTIVE = "Active"
    INACTIVE = "Inactive"


# DTO for chapter lists
class ChapterRead(BaseModel):
    id: int
    is_active: bool
    name: str
    unit_type: Optional[str] = "ACADEMIC"
    lesson_content: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True


# DTO for delivering questions/flashcards to students
class QuestionRead(BaseModel):
    id: int
    chapter_id: int
    question_type: Optional[str] = "MCQ"
    text: str
    options: List[str]
    correct_option_index: Optional[int] = None
    correct_answer: Optional[str] = None
    difficulty: Optional[str] = "Medium"
    explanation: Optional[str] = None
    metadata_json: Optional[Dict[str, Any]] = None
    is_generated: Optional[bool] = False

    class Config:
        from_attributes = True


# DTO for evaluating a single question/flashcard answer
class AnswerCheckRequest(BaseModel):
    question_id: int
    selected_option_index: Optional[int] = None
    selected_option: Optional[str] = None


# DTO returning immediate correctness and explanation
class AnswerCheckResponse(BaseModel):
    is_correct: bool
    correct_option_index: Optional[int] = None
    correct_answer: Optional[str] = None
    explanation: Optional[str] = None


# DTOs for submitting full practice session
class ExamAnswerSubmission(BaseModel):
    question_id: int
    selected_option_index: Optional[int] = None
    selected_answer: Optional[str] = None


class QuestionSubmissionItem(BaseModel):
    question_id: int
    selected_option_index: Optional[int] = None
    selected_answer: Optional[str] = None
    time_spent_seconds: Optional[int] = 0


class ExamSubmission(BaseModel):
    student_id: int
    chapter_id: int
    total_duration_seconds: Optional[int] = 0
    answers: List[QuestionSubmissionItem]


# DTO for saving final test session results
class FinalizeSessionRequest(BaseModel):
    student_name: str
    chapter_id: int
    score: int
    total_questions: int


# DTO for displaying past performance on dashboard
class HistoricalResultRead(BaseModel):
    id: int
    chapter_name: str
    score: float
    total_questions: int
    percentage: float
    completed_at: datetime

    class Config:
        from_attributes = True


# ============================================================
# Admin Question Bank DTOs (PRD Sections 17-21)
# ============================================================

# Request schema for creating a new question
class AdminQuestionCreate(BaseModel):
    chapter_id: int
    question_type: str = Field(default="MCQ")
    text: str = Field(..., min_length=5)
    options: List[str] = Field(..., min_items=1)
    correct_option_index: int = Field(default=0, ge=0, le=3, description="Zero-based index of the correct option (0 to 3)")
    correct_answer: Optional[str] = None
    difficulty: str = Field(default="Medium")
    explanation: Optional[str] = None
    metadata_json: Optional[Dict[str, Any]] = None
    is_generated: Optional[bool] = False
    status: QuestionStatusEnum = Field(default=QuestionStatusEnum.DRAFT)


# Request schema for updating an existing question
class AdminQuestionUpdate(BaseModel):
    question_type: Optional[str] = None
    text: Optional[str] = None
    options: Optional[List[str]] = None
    correct_option_index: Optional[int] = Field(None, ge=0, le=3)
    correct_answer: Optional[str] = None
    difficulty: Optional[str] = None
    explanation: Optional[str] = None
    metadata_json: Optional[Dict[str, Any]] = None
    status: Optional[QuestionStatusEnum] = None


# Request schema to transition question status (PRD Section 17)
class AdminStatusUpdate(BaseModel):
    status: QuestionStatusEnum


# Response schema returning complete question details to admins
class AdminQuestionDetail(BaseModel):
    id: int
    chapter_id: int
    chapter_name: Optional[str] = None
    question_type: Optional[str] = "MCQ"
    text: str
    options: List[str]
    correct_option_index: Optional[int] = None
    correct_answer: Optional[str] = None
    difficulty: Optional[str] = "Medium"
    explanation: Optional[str] = None
    metadata_json: Optional[Dict[str, Any]] = None
    is_generated: Optional[bool] = False
    status: QuestionStatusEnum

    class Config:
        from_attributes = True


# ============================================================
# Academic Hierarchy CRUD Schemas (PRD Section 10)
# ============================================================

class AcademicClassCreate(BaseModel):
    name: str = Field(..., min_length=2)


class AcademicClassRead(BaseModel):
    id: int
    name: str
    is_active: bool

    class Config:
        from_attributes = True


class SubjectCreate(BaseModel):
    class_id: int
    name: str = Field(..., min_length=2)
    category: str = Field(default="ACADEMIC")
    language_code: Optional[str] = None
    proficiency_level: Optional[str] = None


class SubjectRead(BaseModel):
    id: int
    class_id: int
    is_active: bool
    name: str
    category: Optional[str] = "ACADEMIC"
    language_code: Optional[str] = None
    proficiency_level: Optional[str] = None

    class Config:
        from_attributes = True


class ChapterCreate(BaseModel):
    subject_id: int
    name: str = Field(..., min_length=2)
    unit_type: str = Field(default="ACADEMIC")
    lesson_content: Optional[Dict[str, Any]] = None


class EntityRenameRequest(BaseModel):
    name: str = Field(..., min_length=2)