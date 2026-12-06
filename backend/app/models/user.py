
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class User(Base):
    """Database model representing a DocuFlow AI user."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
    )

    full_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    role: Mapped[str] = mapped_column(
        String(30),
        default="member",
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    is_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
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

    # Document relationships
    documents: Mapped[list["Document"]] = relationship(
        back_populates="owner",
        passive_deletes=True,
    )

    versions_created: Mapped[list["DocumentVersion"]] = relationship(
        back_populates="creator",
        foreign_keys="DocumentVersion.created_by",
        passive_deletes=True,
    )

    source_documents_uploaded: Mapped[list["SourceDocument"]] = relationship(
        back_populates="uploader",
        passive_deletes=True,
    )

    section_versions_created: Mapped[
        list["DocumentSectionVersion"]
    ] = relationship(
        back_populates="creator",
        foreign_keys="DocumentSectionVersion.created_by",
        passive_deletes=True,
    )

    # Approval workflow relationships
    approval_requests_created: Mapped[
        list["ApprovalRequest"]
    ] = relationship(
        back_populates="requester",
        foreign_keys="ApprovalRequest.requested_by",
        passive_deletes=True,
    )

    approval_requests_assigned: Mapped[
        list["ApprovalRequest"]
    ] = relationship(
        back_populates="assignee",
        foreign_keys="ApprovalRequest.assigned_to",
        passive_deletes=True,
    )

    approval_events: Mapped[list["ApprovalEvent"]] = relationship(
        back_populates="actor",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email!r})>"
