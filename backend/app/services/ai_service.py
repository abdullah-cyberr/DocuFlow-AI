
from app.ai.base import BaseAIProvider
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
from app.ai.schemas import GeneratedDocument, GeneratedSection


class AIService:
    """Orchestrate AI-powered document generation."""

    def __init__(
        self,
        provider: BaseAIProvider | None = None,
    ) -> None:
        self.provider = provider or get_ai_provider()

    def generate_document(
        self,
        document_type: str,
        requirements: str,
        context: dict | None = None,
    ) -> GeneratedDocument:
        """Generate and validate a complete document."""

        prompt = build_document_prompt(
            document_type=document_type,
            requirements=requirements,
            context=context,
        )

        raw_response = self.provider.generate_text(
            prompt=prompt,
            system_instruction=DOCUMENT_SYSTEM_INSTRUCTION,
        )

        return parse_generated_document(raw_response)

    def generate_section(
        self,
        document_type: str,
        section_key: str,
        heading: str,
        requirements: str,
        context: dict | None = None,
        existing_sections: list[dict] | None = None,
    ) -> GeneratedSection:
        """Generate and validate an individual document section."""

        prompt = build_section_prompt(
            document_type=document_type,
            section_key=section_key,
            heading=heading,
            requirements=requirements,
            context=context,
            existing_sections=existing_sections,
        )

        raw_response = self.provider.generate_text(
            prompt=prompt,
            system_instruction=SECTION_SYSTEM_INSTRUCTION,
        )

        return parse_generated_section(raw_response)
