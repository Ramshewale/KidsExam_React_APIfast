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
if "sslmode" not in DATABASE_URL and "localhost" not in DATABASE_URL:
    connect_args = {"sslmode": "require"}


engine = create_engine(DATABASE_URL)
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
    """Safely add new columns to existing tables on PostgreSQL or SQLite."""
    column_migrations = [
        ("subjects", "category", "VARCHAR(30) NOT NULL DEFAULT 'ACADEMIC'"),
        ("subjects", "language_code", "VARCHAR(10)"),
        ("subjects", "proficiency_level", "VARCHAR(50)"),
        ("chapters", "unit_type", "VARCHAR(30) NOT NULL DEFAULT 'ACADEMIC'"),
        ("chapters", "lesson_content", "JSON"),
        ("questions", "metadata_json", "JSON"),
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