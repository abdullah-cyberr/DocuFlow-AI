
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


class AIDocumentGenerateRequest(BaseModel):
    """Validate input for AI document generation."""

    model_config = ConfigDict(extra="forbid")

    document_type: str = Field(
        min_length=1,
        max_length=50,
    )

    requirements: str = Field(
        min_length=10,
        max_length=10000,
    )

    description: str | None = Field(
        default=None,
        max_length=2000,
    )

    context: dict = Field(default_factory=dict)

    @field_validator(
        "document_type",
        "requirements",
        mode="before",
    )
    @classmethod
    def strip_required_strings(cls, value):
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("description", mode="before")
    @classmethod
    def normalize_description(cls, value):
        if isinstance(value, str):
            return value.strip() or None
        return value


class AIGeneratedSectionResponse(BaseModel):
    """Represent a persisted generated document section."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    section_key: str
    heading: str
    content: str
    position: int


class AIDocumentGenerateResponse(BaseModel):
    """Represent the persisted AI-generated document."""

    document_id: UUID
    title: str
    document_type: str
    status: str
    sections: list[AIGeneratedSectionResponse]
    version_number: int
