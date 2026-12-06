
import pytest
import httpx2

from unittest.mock import MagicMock, patch

from google.genai import errors
from openai import (
    APIConnectionError,
    APIStatusError,
    AuthenticationError,
    RateLimitError,
)
from pydantic import ValidationError
from app.services.ai_service import AIService

from app.ai.base import BaseAIProvider
from app.ai.exceptions import (
    AIAuthenticationError,
    AIConfigurationError,
    AIConnectionError,
    AIProviderError,
    AIRateLimitError,
    AIResponseError,
)
from app.ai.factory import get_ai_provider
from app.ai.parser import (
    parse_generated_document,
    parse_generated_section,
)
from app.ai.prompts import (
    DOCUMENT_SYSTEM_INSTRUCTION,
    SECTION_SYSTEM_INSTRUCTION,
    build_document_prompt,
    build_section_prompt,
)
from uuid import uuid4

from app.schemas.ai import (
    AIDocumentGenerateRequest,
    AIDocumentGenerateResponse,
    AIGeneratedSectionResponse,
)
from app.ai.providers.google_provider import GoogleProvider
from app.ai.providers.openai_provider import OpenAIProvider
from app.ai.schemas import GeneratedDocument, GeneratedSection

def test_factory_selects_openai_provider():
    """Factory should select OpenAI when configured."""

    with patch("app.ai.factory.get_settings") as mock_settings:
        mock_settings.return_value.ai_provider = "openai"

        with patch.object(
            OpenAIProvider,
            "__init__",
            return_value=None,
        ):
            provider = get_ai_provider()

    assert isinstance(provider, OpenAIProvider)


def test_factory_selects_google_provider():
    """Factory should select Google when configured."""

    with patch("app.ai.factory.get_settings") as mock_settings:
        mock_settings.return_value.ai_provider = "google"

        with patch.object(
            GoogleProvider,
            "__init__",
            return_value=None,
        ):
            provider = get_ai_provider()

    assert isinstance(provider, GoogleProvider)


def test_factory_rejects_unsupported_provider():
    """Factory should reject unsupported provider names."""

    with patch("app.ai.factory.get_settings") as mock_settings:
        mock_settings.return_value.ai_provider = "unsupported"

        with pytest.raises(
            AIConfigurationError,
            match="Unsupported AI provider",
        ):
            get_ai_provider()


@pytest.mark.parametrize(
    ("provider_class", "settings_path", "key_name"),
    [
        (
            OpenAIProvider,
            "app.ai.providers.openai_provider.get_settings",
            "openai_api_key",
        ),
        (
            GoogleProvider,
            "app.ai.providers.google_provider.get_settings",
            "google_api_key",
        ),
    ],
)
def test_provider_rejects_missing_api_key(
    provider_class,
    settings_path,
    key_name,
):
    """Providers should reject missing API keys."""

    with patch(settings_path) as mock_settings:
        setattr(mock_settings.return_value, key_name, None)

        with pytest.raises(AIAuthenticationError):
            provider_class()


def test_providers_implement_common_interface():
    """Both providers should implement the common interface."""

    assert issubclass(OpenAIProvider, BaseAIProvider)
    assert issubclass(GoogleProvider, BaseAIProvider)


@pytest.mark.parametrize(
    ("provider_class", "settings_path"),
    [
        (
            OpenAIProvider,
            "app.ai.providers.openai_provider.get_settings",
        ),
        (
            GoogleProvider,
            "app.ai.providers.google_provider.get_settings",
        ),
    ],
)
def test_provider_rejects_empty_prompt(
    provider_class,
    settings_path,
):
    """Providers should reject empty prompts before API calls."""

    with patch(settings_path) as mock_settings:
        mock_settings.return_value.openai_api_key = "test-key"
        mock_settings.return_value.google_api_key = "test-key"

        with patch(
            "app.ai.providers.openai_provider.OpenAI"
        ) as mock_openai, patch(
            "app.ai.providers.google_provider.genai.Client"
        ) as mock_google:

            provider = provider_class()

            with pytest.raises(AIResponseError):
                provider.generate_text("   ")

            mock_openai.return_value.chat.completions.create.assert_not_called()
            mock_google.return_value.models.generate_content.assert_not_called()


def test_generated_section_schema():
    """Generated sections should validate correctly."""

    section = GeneratedSection(
        section_key="introduction",
        heading="Introduction",
        content="Document introduction.",
    )

    assert section.section_key == "introduction"


def test_generated_document_schema():
    """Generated documents should validate correctly."""

    document = GeneratedDocument(
        title="Project Proposal",
        document_type="proposal",
        sections=[
            {
                "section_key": "introduction",
                "heading": "Introduction",
                "content": "Project overview.",
            }
        ],
    )

    assert document.title == "Project Proposal"
    assert len(document.sections) == 1


def test_generated_document_rejects_empty_sections():
    """Generated documents must contain at least one section."""

    with pytest.raises(ValidationError):
        GeneratedDocument(
            title="Project Proposal",
            document_type="proposal",
            sections=[],
        )


def test_generated_document_rejects_extra_fields():
    """Unexpected AI output fields should be rejected."""

    with pytest.raises(ValidationError):
        GeneratedDocument(
            title="Project Proposal",
            document_type="proposal",
            sections=[
                {
                    "section_key": "introduction",
                    "heading": "Introduction",
                    "content": "Project overview.",
                    "unexpected": "not allowed",
                }
            ],
        )



@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("section_key", "   "),
        ("heading", "   "),
        ("content", "   "),
    ],
)
def test_generated_section_rejects_whitespace_only_values(
    field,
    value,
):
    """Generated sections must reject whitespace-only values."""

    section_data = {
        "section_key": "introduction",
        "heading": "Introduction",
        "content": "Project overview.",
    }

    section_data[field] = value

    with pytest.raises(ValidationError):
        GeneratedSection(**section_data)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("title", "   "),
        ("document_type", "   "),
    ],
)
def test_generated_document_rejects_whitespace_only_values(
    field,
    value,
):
    """Generated documents must reject whitespace-only required values."""

    document_data = {
        "title": "Project Proposal",
        "document_type": "proposal",
        "sections": [
            {
                "section_key": "introduction",
                "heading": "Introduction",
                "content": "Project overview.",
            }
        ],
    }

    document_data[field] = value

    with pytest.raises(ValidationError):
        GeneratedDocument(**document_data)


from unittest.mock import MagicMock, patch

from google.genai import errors

from app.ai.exceptions import (
    AIAuthenticationError,
    AIProviderError,
    AIRateLimitError,
)


@pytest.mark.parametrize("status_code", [401, 403])
def test_google_provider_maps_authentication_errors(status_code):
    """Google authentication errors should be mapped correctly."""

    with patch(
        "app.ai.providers.google_provider.get_settings"
    ) as mock_settings:
        mock_settings.return_value.google_api_key = "test-key"

        with patch(
            "app.ai.providers.google_provider.genai.Client"
        ) as mock_client:
            provider = GoogleProvider()
            provider.client.models.generate_content.side_effect = (
                errors.ClientError(
                    code=status_code,
                    response_json={"error": "Authentication failed"},
                )
            )

            with pytest.raises(AIAuthenticationError):
                provider.generate_text("Generate a document")


def test_google_provider_maps_rate_limit_error():
    """Google rate limit errors should be mapped correctly."""

    with patch(
        "app.ai.providers.google_provider.get_settings"
    ) as mock_settings:
        mock_settings.return_value.google_api_key = "test-key"

        with patch(
            "app.ai.providers.google_provider.genai.Client"
        ):
            provider = GoogleProvider()
            provider.client.models.generate_content.side_effect = (
                errors.ClientError(
                    code=429,
                    response_json={"error": "Rate limit exceeded"},
                )
            )

            with pytest.raises(AIRateLimitError):
                provider.generate_text("Generate a document")


def test_google_provider_maps_server_errors():
    """Google server errors should be mapped correctly."""

    with patch(
        "app.ai.providers.google_provider.get_settings"
    ) as mock_settings:
        mock_settings.return_value.google_api_key = "test-key"

        with patch(
            "app.ai.providers.google_provider.genai.Client"
        ):
            provider = GoogleProvider()
            provider.client.models.generate_content.side_effect = (
                errors.ServerError(
                    code=500,
                    response_json={"error": "Internal server error"},
                )
            )

            with pytest.raises(AIProviderError):
                provider.generate_text("Generate a document")


def test_google_provider_maps_generic_api_errors():
    """Unexpected Google API errors should be mapped safely."""

    with patch(
        "app.ai.providers.google_provider.get_settings"
    ) as mock_settings:
        mock_settings.return_value.google_api_key = "test-key"

        with patch(
            "app.ai.providers.google_provider.genai.Client"
        ):
            provider = GoogleProvider()
            provider.client.models.generate_content.side_effect = (
                errors.APIError(
                    code=400,
                    response_json={"error": "Unexpected API error"},
                )
            )

            with pytest.raises(AIProviderError):
                provider.generate_text("Generate a document")



import httpx2

from openai import (
    APIConnectionError,
    APIStatusError,
    AuthenticationError,
    RateLimitError,
)

from app.ai.exceptions import (
    AIConnectionError,
)


def create_openai_http_response(status_code):
    """Create a mock HTTP response for OpenAI SDK errors."""

    request = httpx2.Request(
        "POST",
        "https://api.openai.com/v1/chat/completions",
    )

    return httpx2.Response(
        status_code=status_code,
        request=request,
        json={"error": {"message": "Test error"}},
    )


def test_openai_provider_maps_authentication_error():
    """OpenAI authentication errors should be mapped correctly."""

    with patch(
        "app.ai.providers.openai_provider.get_settings"
    ) as mock_settings:
        mock_settings.return_value.openai_api_key = "test-key"

        with patch(
            "app.ai.providers.openai_provider.OpenAI"
        ):
            provider = OpenAIProvider()

            response = create_openai_http_response(401)

            provider.client.chat.completions.create.side_effect = (
                AuthenticationError(
                    "Authentication failed",
                    response=response,
                    body={"error": "Unauthorized"},
                )
            )

            with pytest.raises(AIAuthenticationError):
                provider.generate_text("Generate a document")


def test_openai_provider_maps_rate_limit_error():
    """OpenAI rate limit errors should be mapped correctly."""

    with patch(
        "app.ai.providers.openai_provider.get_settings"
    ) as mock_settings:
        mock_settings.return_value.openai_api_key = "test-key"

        with patch(
            "app.ai.providers.openai_provider.OpenAI"
        ):
            provider = OpenAIProvider()

            response = create_openai_http_response(429)

            provider.client.chat.completions.create.side_effect = (
                RateLimitError(
                    "Rate limit exceeded",
                    response=response,
                    body={"error": "Too many requests"},
                )
            )

            with pytest.raises(AIRateLimitError):
                provider.generate_text("Generate a document")


def test_openai_provider_maps_connection_error():
    """OpenAI connection errors should be mapped correctly."""

    with patch(
        "app.ai.providers.openai_provider.get_settings"
    ) as mock_settings:
        mock_settings.return_value.openai_api_key = "test-key"

        with patch(
            "app.ai.providers.openai_provider.OpenAI"
        ):
            provider = OpenAIProvider()

            request = httpx2.Request(
                "POST",
                "https://api.openai.com/v1/chat/completions",
            )

            provider.client.chat.completions.create.side_effect = (
                APIConnectionError(request=request)
            )

            with pytest.raises(AIConnectionError):
                provider.generate_text("Generate a document")


def test_openai_provider_maps_generic_status_error():
    """OpenAI generic status errors should be mapped correctly."""

    with patch(
        "app.ai.providers.openai_provider.get_settings"
    ) as mock_settings:
        mock_settings.return_value.openai_api_key = "test-key"

        with patch(
            "app.ai.providers.openai_provider.OpenAI"
        ):
            provider = OpenAIProvider()

            response = create_openai_http_response(500)

            provider.client.chat.completions.create.side_effect = (
                APIStatusError(
                    "Internal server error",
                    response=response,
                    body={"error": "Server error"},
                )
            )

            with pytest.raises(AIProviderError):
                provider.generate_text("Generate a document")


import json

from app.ai.prompts import (
    DOCUMENT_SYSTEM_INSTRUCTION,
    SECTION_SYSTEM_INSTRUCTION,
    build_document_prompt,
    build_section_prompt,
)


def test_document_system_instruction_contains_json_structure():
    """Document instruction should require structured JSON output."""

    assert "valid JSON only" in DOCUMENT_SYSTEM_INSTRUCTION
    assert '"title"' in DOCUMENT_SYSTEM_INSTRUCTION
    assert '"sections"' in DOCUMENT_SYSTEM_INSTRUCTION


def test_section_system_instruction_contains_json_structure():
    """Section instruction should require structured JSON output."""

    assert "valid JSON only" in SECTION_SYSTEM_INSTRUCTION
    assert '"section_key"' in SECTION_SYSTEM_INSTRUCTION
    assert '"content"' in SECTION_SYSTEM_INSTRUCTION


def test_build_document_prompt():
    """Document prompt should include all supplied input."""

    prompt = build_document_prompt(
        document_type="proposal",
        requirements="Create a project proposal.",
        context={"organization": "Example Ltd"},
    )

    assert "proposal" in prompt
    assert "Create a project proposal." in prompt
    assert "Example Ltd" in prompt


def test_build_document_prompt_without_context():
    """Document prompt should support missing optional context."""

    prompt = build_document_prompt(
        document_type="report",
        requirements="Create a professional report.",
    )

    payload = json.loads(prompt.split("\n\n", 1)[1])

    assert payload["document_type"] == "report"
    assert payload["additional_context"] == {}


def test_build_section_prompt():
    """Section prompt should include section-specific information."""

    prompt = build_section_prompt(
        document_type="proposal",
        section_key="introduction",
        heading="Introduction",
        requirements="Explain the project background.",
        context={"organization": "Example Ltd"},
        existing_sections=[
            {
                "section_key": "overview",
                "heading": "Overview",
                "content": "Project overview.",
            }
        ],
    )

    assert "introduction" in prompt
    assert "Introduction" in prompt
    assert "Explain the project background." in prompt
    assert "Example Ltd" in prompt
    assert "Project overview." in prompt


def test_build_section_prompt_without_optional_data():
    """Section prompt should support missing optional data."""

    prompt = build_section_prompt(
        document_type="report",
        section_key="conclusion",
        heading="Conclusion",
        requirements="Summarize the findings.",
    )

    payload = json.loads(prompt.split("\n\n", 1)[1])

    assert payload["additional_context"] == {}
    assert payload["existing_sections"] == []


def test_parse_generated_document():
    """Parser should return a validated generated document."""

    raw_response = """
    {
        "title": "Project Proposal",
        "document_type": "proposal",
        "sections": [
            {
                "section_key": "introduction",
                "heading": "Introduction",
                "content": "Project introduction."
            }
        ]
    }
    """

    document = parse_generated_document(raw_response)

    assert isinstance(document, GeneratedDocument)
    assert document.title == "Project Proposal"
    assert len(document.sections) == 1


def test_parse_generated_document_rejects_empty_response():
    """Parser should reject an empty document response."""

    with pytest.raises(AIResponseError):
        parse_generated_document("   ")


def test_parse_generated_document_rejects_invalid_json():
    """Parser should reject malformed JSON."""

    with pytest.raises(AIResponseError, match="invalid JSON"):
        parse_generated_document("{invalid json}")


def test_parse_generated_document_rejects_invalid_structure():
    """Parser should reject invalid document structures."""

    raw_response = """
    {
        "title": "Project Proposal",
        "document_type": "proposal",
        "sections": []
    }
    """

    with pytest.raises(AIResponseError, match="invalid document structure"):
        parse_generated_document(raw_response)


def test_parse_generated_section():
    """Parser should return a validated generated section."""

    raw_response = """
    {
        "section_key": "introduction",
        "heading": "Introduction",
        "content": "Project introduction."
    }
    """

    section = parse_generated_section(raw_response)

    assert isinstance(section, GeneratedSection)
    assert section.section_key == "introduction"
    assert section.content == "Project introduction."


def test_parse_generated_section_rejects_empty_response():
    """Parser should reject an empty section response."""

    with pytest.raises(AIResponseError):
        parse_generated_section("")


def test_parse_generated_section_rejects_invalid_json():
    """Parser should reject malformed section JSON."""

    with pytest.raises(AIResponseError, match="invalid JSON"):
        parse_generated_section("{invalid json}")


def test_parse_generated_section_rejects_invalid_structure():
    """Parser should reject invalid section structures."""

    raw_response = """
    {
        "section_key": "introduction",
        "heading": "",
        "content": "Project introduction."
    }
    """

    with pytest.raises(AIResponseError, match="invalid section structure"):
        parse_generated_section(raw_response)

def test_ai_service_generates_document():
    """AI service should generate a validated document."""

    mock_provider = MagicMock(spec=BaseAIProvider)

    mock_provider.generate_text.return_value = """
    {
        "title": "Project Proposal",
        "document_type": "proposal",
        "sections": [
            {
                "section_key": "introduction",
                "heading": "Introduction",
                "content": "Project introduction."
            }
        ]
    }
    """

    service = AIService(provider=mock_provider)

    document = service.generate_document(
        document_type="proposal",
        requirements="Create a project proposal.",
    )

    assert isinstance(document, GeneratedDocument)
    assert document.title == "Project Proposal"

    mock_provider.generate_text.assert_called_once()


def test_ai_service_generates_section():
    """AI service should generate a validated section."""

    mock_provider = MagicMock(spec=BaseAIProvider)

    mock_provider.generate_text.return_value = """
    {
        "section_key": "introduction",
        "heading": "Introduction",
        "content": "Project introduction."
    }
    """

    service = AIService(provider=mock_provider)

    section = service.generate_section(
        document_type="proposal",
        section_key="introduction",
        heading="Introduction",
        requirements="Explain the project background.",
    )

    assert isinstance(section, GeneratedSection)
    assert section.section_key == "introduction"

    mock_provider.generate_text.assert_called_once()


def test_ai_service_passes_document_system_instruction():
    """Document generation should use the document system instruction."""

    mock_provider = MagicMock(spec=BaseAIProvider)
    mock_provider.generate_text.return_value = """
    {
        "title": "Project Proposal",
        "document_type": "proposal",
        "sections": [
            {
                "section_key": "introduction",
                "heading": "Introduction",
                "content": "Project introduction."
            }
        ]
    }
    """

    service = AIService(provider=mock_provider)

    service.generate_document(
        document_type="proposal",
        requirements="Create a proposal.",
    )

    call_kwargs = mock_provider.generate_text.call_args.kwargs

    assert (
        call_kwargs["system_instruction"]
        == DOCUMENT_SYSTEM_INSTRUCTION
    )


def test_ai_service_passes_section_system_instruction():
    """Section generation should use the section system instruction."""

    mock_provider = MagicMock(spec=BaseAIProvider)
    mock_provider.generate_text.return_value = """
    {
        "section_key": "introduction",
        "heading": "Introduction",
        "content": "Project introduction."
    }
    """

    service = AIService(provider=mock_provider)

    service.generate_section(
        document_type="proposal",
        section_key="introduction",
        heading="Introduction",
        requirements="Explain the background.",
    )

    call_kwargs = mock_provider.generate_text.call_args.kwargs

    assert (
        call_kwargs["system_instruction"]
        == SECTION_SYSTEM_INSTRUCTION
    )


def test_ai_service_propagates_invalid_document_response():
    """AI service should propagate document parsing errors."""

    mock_provider = MagicMock(spec=BaseAIProvider)
    mock_provider.generate_text.return_value = "{invalid json}"

    service = AIService(provider=mock_provider)

    with pytest.raises(AIResponseError):
        service.generate_document(
            document_type="proposal",
            requirements="Create a proposal.",
        )


def test_ai_service_propagates_invalid_section_response():
    """AI service should propagate section parsing errors."""

    mock_provider = MagicMock(spec=BaseAIProvider)
    mock_provider.generate_text.return_value = "{invalid json}"

    service = AIService(provider=mock_provider)

    with pytest.raises(AIResponseError):
        service.generate_section(
            document_type="proposal",
            section_key="introduction",
            heading="Introduction",
            requirements="Write an introduction.",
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