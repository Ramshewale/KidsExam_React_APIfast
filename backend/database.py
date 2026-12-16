import json
import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker

# Load environment variables from the .env configuration file
env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=env_path)

DATABASE_URL = os.getenv("DATABASE_URL", "")

# Fix Supabase URL scheme compatibility for SQLAlchemy
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://") and "+psycopg" not in DATABASE_URL:
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)

# Ensure SSL requirement for Supabase cloud connections
connect_args = {}
if DATABASE_URL and "sslmode" not in DATABASE_URL and "localhost" not in DATABASE_URL and "127.0.0.1" not in DATABASE_URL and not DATABASE_URL.startswith("sqlite"):
    connect_args = {"sslmode": "require"}


engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=300,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# Yield an isolated database session per request and close it automatically
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_schema_columns():
    """Safely add any missing columns to existing tables on PostgreSQL or SQLite and backfill legacy rows."""
    column_migrations = [
        # Academic hierarchy
        ("academic_classes", "board", "VARCHAR(50) DEFAULT 'CBSE'"),
        ("subjects", "category", "VARCHAR(30) NOT NULL DEFAULT 'ACADEMIC'"),
        ("subjects", "language_code", "VARCHAR(10)"),
        ("subjects", "proficiency_level", "VARCHAR(50)"),
        ("chapters", "unit_type", "VARCHAR(30) NOT NULL DEFAULT 'ACADEMIC'"),
        ("chapters", "lesson_content", "JSON"),
        # Questions
        ("questions", "question_type", "VARCHAR(30) DEFAULT 'MCQ'"),
        ("questions", "image_url", "VARCHAR(500)"),
        ("questions", "correct_option_index", "SMALLINT"),
        ("questions", "explanation", "TEXT"),
        ("questions", "metadata_json", "JSON"),
        ("questions", "is_generated", "BOOLEAN NOT NULL DEFAULT FALSE"),
        ("questions", "created_at", "TIMESTAMP"),
        # Users (Parents & Students)
        ("parents", "phone_number", "VARCHAR(20)"),
        ("parents", "city", "VARCHAR(100)"),
        ("parents", "subscription_status", "VARCHAR(30) DEFAULT 'TRIAL'"),
        ("parents", "trial_ends_at", "TIMESTAMP"),
        ("students", "streak_days", "INTEGER DEFAULT 0"),
        ("students", "last_active_date", "TIMESTAMP"),
        # Exam results
        ("test_results", "duration_seconds", "INTEGER DEFAULT 0"),
    ]
    dialect = engine.dialect.name
    with engine.begin() as conn:
        for table, col, ddl in column_migrations:
            if dialect == "postgresql":
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {col} {ddl}"))
            elif dialect == "sqlite":
                cols = [row[1] for row in conn.execute(text(f"PRAGMA table_info({table})")).fetchall()]
                if col not in cols:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col} {ddl}"))

        # Backfill correct_option_index for legacy rows created before index tracking existed
        legacy_rows = conn.execute(
            text("SELECT id, options, correct_answer FROM questions WHERE correct_option_index IS NULL")
        ).fetchall()
        for row_id, raw_opts, correct_ans in legacy_rows:
            opts = json.loads(raw_opts) if isinstance(raw_opts, str) else (raw_opts or [])
            idx = 0
            if correct_ans is not None and isinstance(opts, list):
                target = str(correct_ans).strip()
                for i, opt in enumerate(opts):
                    if str(opt).strip() == target:
                        idx = i
                        break
            conn.execute(
                text("UPDATE questions SET correct_option_index = :idx WHERE id = :id"),
                {"idx": idx, "id": row_id},
            )