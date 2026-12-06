
import pytest
from pydantic import ValidationError

from app.schemas.ai import AIDocumentGenerateRequest


def test_valid_ai_document_request():
    request = AIDocumentGenerateRequest(
        document_type="Business Proposal",
        requirements="Generate a professional business proposal.",
        description="Proposal for a software company.",
        context={"organization": "Example Company"},
    )

    assert request.document_type == "Business Proposal"
    assert request.requirements == (
        "Generate a professional business proposal."
    )
    assert request.description == (
        "Proposal for a software company."
    )
    assert request.context == {
        "organization": "Example Company"
    }


def test_request_strips_required_strings():
    request = AIDocumentGenerateRequest(
        document_type="  Report  ",
        requirements="  Generate a detailed report.  ",
    )

    assert request.document_type == "Report"
    assert request.requirements == "Generate a detailed report."


def test_empty_description_becomes_none():
    request = AIDocumentGenerateRequest(
        document_type="Report",
        requirements="Generate a detailed report.",
        description="   ",
    )

    assert request.description is None


def test_context_defaults_to_empty_dictionary():
    request = AIDocumentGenerateRequest(
        document_type="Report",
        requirements="Generate a detailed report.",
    )

    assert request.context == {}


@pytest.mark.parametrize(
    "field,value",
    [
        ("document_type", "   "),
        ("requirements", "   "),
    ],
)
def test_request_rejects_whitespace_only_required_fields(
    field,
    value,
):
    payload = {
        "document_type": "Report",
        "requirements": "Generate a detailed report.",
    }
    payload[field] = value

    with pytest.raises(ValidationError):
        AIDocumentGenerateRequest(**payload)


def test_request_rejects_short_requirements():
    with pytest.raises(ValidationError):
        AIDocumentGenerateRequest(
            document_type="Report",
            requirements="Short",
        )


def test_request_rejects_extra_fields():
    with pytest.raises(ValidationError):
        AIDocumentGenerateRequest(
            document_type="Report",
            requirements="Generate a detailed report.",
            unexpected_field="not allowed",
        )


def test_request_rejects_too_long_document_type():
    with pytest.raises(ValidationError):
        AIDocumentGenerateRequest(
            document_type="R" * 51,
            requirements="Generate a detailed report.",
        )


def test_request_rejects_too_long_requirements():
    with pytest.raises(ValidationError):
        AIDocumentGenerateRequest(
            document_type="Report",
            requirements="R" * 10001,
        )


from uuid import uuid4

from app.schemas.ai import (
    AIDocumentGenerateResponse,
    AIGeneratedSectionResponse,
)


def test_generated_section_response():
    section_id = uuid4()

    section = AIGeneratedSectionResponse(
        id=section_id,
        section_key="introduction",
        heading="Introduction",
        content="This is an introduction.",
        position=1,
    )

    assert section.id == section_id
    assert section.section_key == "introduction"
    assert section.position == 1


def test_generated_document_response():
    document_id = uuid4()
    section_id = uuid4()

    response = AIDocumentGenerateResponse(
        document_id=document_id,
        title="Business Proposal",
        document_type="proposal",
        status="draft",
        sections=[
            {
                "id": section_id,
                "section_key": "introduction",
                "heading": "Introduction",
                "content": "Proposal introduction.",
                "position": 1,
            }
        ],
        version_number=1,
    )

    assert response.document_id == document_id
    assert response.version_number == 1
    assert len(response.sections) == 1
    assert response.sections[0].id == section_id


def test_generated_section_rejects_invalid_uuid():
    with pytest.raises(ValidationError):
        AIGeneratedSectionResponse(
            id="invalid-uuid",
            section_key="introduction",
            heading="Introduction",
            content="Content",
            position=1,
        )
