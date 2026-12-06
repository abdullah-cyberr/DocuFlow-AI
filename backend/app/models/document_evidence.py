
import uuid
from datetime import datetime

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class DocumentEvidence(Base):
    """Database model linking document sections to source evidence."""

    __tablename__ = "document_evidence"

    __table_args__ = (
        UniqueConstraint(
            "section_id",
            "evidence_id",
            name="uq_section_evidence",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    section_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("document_sections.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    evidence_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("evidence.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    relationship_type: Mapped[str] = mapped_column(
        String(50),
        default="supports",
        nullable=False,
    )

    relevance_score: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    section: Mapped["DocumentSection"] = relationship(
        back_populates="document_evidence",
    )

    evidence: Mapped["Evidence"] = relationship(
        back_populates="document_evidence",
    )

    def __repr__(self) -> str:
        return (
            f"<DocumentEvidence("
            f"section_id={self.section_id}, "
            f"evidence_id={self.evidence_id})>"
        )

