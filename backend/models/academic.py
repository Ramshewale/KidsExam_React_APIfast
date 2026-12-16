from database import Base
from sqlalchemy import Column, ForeignKey, Integer, String, Boolean, JSON
from sqlalchemy.orm import relationship


# Class/Grade level entity (PRD Section 10)
class AcademicClass(Base):
    __tablename__ = "academic_classes"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), nullable=False, unique=True)
    board = Column(String(50), default="CBSE", nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    subjects = relationship("Subject", back_populates="academic_class", cascade="all, delete-orphan")


# Subject entity linked to Class (PRD Section 10)
class Subject(Base):
    __tablename__ = "subjects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    class_id = Column(Integer, ForeignKey("academic_classes.id"), nullable=False)
    category = Column(String(30), default="ACADEMIC", nullable=False)  # ACADEMIC | LANGUAGE
    language_code = Column(String(10), nullable=True)  # en | de | hi | mr
    proficiency_level = Column(String(50), nullable=True)  # Beginner (A1) | Elementary (A2)
    is_active = Column(Boolean, default=True, nullable=False)

    academic_class = relationship("AcademicClass", back_populates="subjects")
    chapters = relationship("Chapter", back_populates="subject", cascade="all, delete-orphan")


# Chapter entity linked to Subject (PRD Section 10)
class Chapter(Base):
    __tablename__ = "chapters"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id"), nullable=False)
    unit_type = Column(String(30), default="ACADEMIC", nullable=False)  # ACADEMIC | VOCABULARY | GRAMMAR
    lesson_content = Column(JSON, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    subject = relationship("Subject", back_populates="chapters")
    questions = relationship("Question", back_populates="chapter", cascade="all, delete-orphan")