
from datetime import datetime
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


class DocumentCreate(BaseModel):
    """Validate data for creating a document."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=255)
    document_type: str = Field(min_length=1, max_length=50)
    description: str | None = None

    @field_validator("title", "document_type", mode="before")
    @classmethod
    def strip_required_strings(cls, value):
        """Remove surrounding whitespace from required strings."""

        if isinstance(value, str):
            return value.strip()

        return value

    @field_validator("description", mode="before")
    @classmethod
    def normalize_description(cls, value):
        """Normalize empty descriptions to None."""

        if isinstance(value, str):
            return value.strip() or None

        return value


class DocumentUpdate(BaseModel):
    """Validate data for updating an existing document."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(
        default=None,
        min_length=1,
        max_length=255,
    )
    document_type: str | None = Field(
        default=None,
        min_length=1,
        max_length=50,
    )
    description: str | None = None

    @field_validator("title", "document_type", mode="before")
    @classmethod
    def validate_required_strings(cls, value):
        """Reject null values and remove surrounding whitespace."""

        if value is None:
            raise ValueError("This field cannot be null.")

        if isinstance(value, str):
            return value.strip()

        return value

    @field_validator("description", mode="before")
    @classmethod
    def normalize_description(cls, value):
        """Normalize empty descriptions to None."""

        if isinstance(value, str):
            return value.strip() or None

        return value


class DocumentResponse(BaseModel):
    """Return safe document information."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    title: str
    document_type: str
    description: str | None
    status: str
    created_at: datetime
    updated_at: datetime


class DocumentListResponse(BaseModel):
    """Return a paginated list of documents."""

    items: list[DocumentResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
