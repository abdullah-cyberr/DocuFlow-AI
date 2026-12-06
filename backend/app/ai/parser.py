
import json

from pydantic import ValidationError

from app.ai.exceptions import AIResponseError
from app.ai.schemas import GeneratedDocument, GeneratedSection


def parse_generated_document(
    raw_response: str,
) -> GeneratedDocument:
    """Parse and validate a complete AI-generated document."""

    if not isinstance(raw_response, str) or not raw_response.strip():
        raise AIResponseError(
            "AI returned an empty or invalid document response."
        )

    try:
        response_data = json.loads(raw_response)

        return GeneratedDocument.model_validate(response_data)

    except json.JSONDecodeError:
        raise AIResponseError(
            "AI returned invalid JSON for the document."
        ) from None

    except ValidationError:
        raise AIResponseError(
            "AI returned an invalid document structure."
        ) from None


def parse_generated_section(
    raw_response: str,
) -> GeneratedSection:
    """Parse and validate one AI-generated document section."""

    if not isinstance(raw_response, str) or not raw_response.strip():
        raise AIResponseError(
            "AI returned an empty or invalid section response."
        )

    try:
        response_data = json.loads(raw_response)

        return GeneratedSection.model_validate(response_data)

    except json.JSONDecodeError:
        raise AIResponseError(
            "AI returned invalid JSON for the section."
        ) from None

    except ValidationError:
        raise AIResponseError(
            "AI returned an invalid section structure."
        ) from None
