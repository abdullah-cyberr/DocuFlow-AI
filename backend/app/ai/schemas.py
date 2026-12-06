
from pydantic import BaseModel, ConfigDict, Field, field_validator


class GeneratedSection(BaseModel):
    """Represent one AI-generated document section."""

    model_config = ConfigDict(extra="forbid")

    section_key: str = Field(min_length=1, max_length=100)
    heading: str = Field(min_length=1, max_length=255)
    content: str = Field(min_length=1)

    @field_validator(
        "section_key",
        "heading",
        "content",
        mode="before",
    )
    @classmethod
    def strip_string_values(cls, value):
        """Remove surrounding whitespace before validation."""

        if isinstance(value, str):
            return value.strip()

        return value


class GeneratedDocument(BaseModel):
    """Represent a complete AI-generated document."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=255)
    document_type: str = Field(min_length=1, max_length=50)
    sections: list[GeneratedSection] = Field(min_length=1)

    @field_validator(
        "title",
        "document_type",
        mode="before",
    )
    @classmethod
    def strip_required_values(cls, value):
        """Normalize required strings before validation."""

        if isinstance(value, str):
            return value.strip()

        return value
