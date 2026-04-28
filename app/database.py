"""SQLAlchemy async engine, session factory, and ORM models."""

from datetime import date

from pgvector.sqlalchemy import Vector
from sqlalchemy import Date, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.config import settings

# --- Engine & Session ---

engine = create_async_engine(
    settings.database_url,
    echo=False,
    pool_size=5,
    max_overflow=10,
)

async_session = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


# --- Base ---

class Base(DeclarativeBase):
    """Declarative base for all ORM models."""

    pass


# --- ORM Model ---

class LawSectionRow(Base):
    """One section (มาตรา) of a Thai law stored in PostgreSQL.

    Maps 1-to-1 with the Pydantic LawSection model.
    The embedding column is nullable — populated in Day 3.
    """

    __tablename__ = "law_sections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Identity
    law_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    law_name: Mapped[str] = mapped_column(String(500), nullable=False)
    section_num: Mapped[int] = mapped_column(Integer, nullable=False)
    section_label: Mapped[str] = mapped_column(String(50), nullable=False)

    # Hierarchy (optional)
    book: Mapped[str | None] = mapped_column(String(200), nullable=True)
    title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    chapter: Mapped[str | None] = mapped_column(String(200), nullable=True)
    division: Mapped[str | None] = mapped_column(String(200), nullable=True)

    # Content
    heading: Mapped[str | None] = mapped_column(Text, nullable=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    paragraphs: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, default=list)

    # Metadata
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    scraped_at: Mapped[date] = mapped_column(Date, nullable=False)
    last_amended: Mapped[date | None] = mapped_column(Date, nullable=True)

    # Vector embedding — nullable, populated in Day 3
    embedding = mapped_column(Vector(1024), nullable=True)

    # --- Table-level indexes ---
    __table_args__ = (
        # Unique constraint: one section per law
        Index("uq_law_section", "law_id", "section_num", unique=True),
        # GIN index for Thai text search (trigram-based)
        Index(
            "idx_law_sections_text_gin",
            "text",
            postgresql_using="gin",
            postgresql_ops={"text": "gin_trgm_ops"},
        ),
    )

    def __repr__(self) -> str:
        return f"<LawSectionRow {self.law_id} §{self.section_num}>"
