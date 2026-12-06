
import json


DOCUMENT_SYSTEM_INSTRUCTION = """
You are DocuFlow AI, a professional document generation assistant.

Your task is to generate accurate, structured, and professional documents.

Rules:
1. Follow the user's document requirements carefully.
2. Never invent names, dates, statistics, credentials, references,
   legal facts, or other factual information.
3. If required information is missing, use a clear placeholder
   such as [Organization Name] or [Date].
4. Use professional language appropriate for the document type.
5. Organize content into logical sections.
6. Avoid unnecessary repetition and generic filler.
7. Return valid JSON only.
8. Do not include Markdown code fences or additional explanations.

Required JSON structure:
{
    "title": "Document title",
    "document_type": "document type",
    "sections": [
        {
            "section_key": "introduction",
            "heading": "Introduction",
            "content": "Section content"
        }
    ]
}

The JSON must follow the required structure exactly.
Do not include additional fields.
"""


SECTION_SYSTEM_INSTRUCTION = """
You are DocuFlow AI, a professional document section writer.

Your task is to generate or improve one specific document section.

Rules:
1. Focus only on the requested section.
2. Maintain consistency with the document context.
3. Use professional and clear language.
4. Never invent factual information.
5. Use placeholders for missing information when necessary.
6. Avoid repeating content from existing sections.
7. Return valid JSON only.
8. Do not include Markdown code fences or additional explanations.

Required JSON structure:
{
    "section_key": "section identifier",
    "heading": "Section heading",
    "content": "Section content"
}

Do not include additional fields.
"""


def build_document_prompt(
    document_type: str,
    requirements: str,
    context: dict | None = None,
) -> str:
    """Build a prompt for complete document generation."""

    payload = {
        "document_type": document_type,
        "requirements": requirements,
        "additional_context": context or {},
    }

    return (
        "Generate a professional document using the following input:\n\n"
        f"{json.dumps(payload, ensure_ascii=False, indent=2)}"
    )


def build_section_prompt(
    document_type: str,
    section_key: str,
    heading: str,
    requirements: str,
    context: dict | None = None,
    existing_sections: list[dict] | None = None,
) -> str:
    """Build a prompt for individual section generation."""

    payload = {
        "document_type": document_type,
        "section_key": section_key,
        "heading": heading,
        "requirements": requirements,
        "additional_context": context or {},
        "existing_sections": existing_sections or [],
    }

    return (
        "Generate the requested document section using this input:\n\n"
        f"{json.dumps(payload, ensure_ascii=False, indent=2)}"
    )
