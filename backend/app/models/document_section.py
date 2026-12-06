
import uuid
from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class DocumentSection(Base):
    """Database model representing an individual document section."""

    __tablename__ = "document_sections"

    __table_args__ = (
        UniqueConstraint(
            "document_id",
            "section_key",
            name="uq_document_section_key",
        ),
        UniqueConstraint(
            "document_id",
            "position",
            name="uq_document_section_position",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    document_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    section_key: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    heading: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    content: Mapped[str] = mapped_column(
        Text,
        default="",
        nullable=False,
    )

    position: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    document: Mapped["Document"] = relationship(
        back_populates="sections",
    )

    versions: Mapped[list["DocumentSectionVersion"]] = relationship(
        back_populates="section",
        passive_deletes=True,
        order_by="DocumentSectionVersion.version_number",
    )

    document_evidence: Mapped[list["DocumentEvidence"]] = relationship(
        back_populates="section",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return (
            f"<DocumentSection("
            f"heading={self.heading!r}, "
            f"position={self.position})>"
        )

