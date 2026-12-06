
import json
import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError

from app.ai.exceptions import AIProviderError
from app.api.dependencies import DbSession, require_roles
from app.core.roles import UserRole
from app.models.document import Document
from app.models.document_section import DocumentSection
from app.models.document_section_version import DocumentSectionVersion
from app.models.document_version import DocumentVersion
from app.models.user import User
from app.schemas.ai import (
    AIDocumentGenerateRequest,
    AIDocumentGenerateResponse,
    AIGeneratedSectionResponse,
)
from app.services.ai_service import AIService


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/ai",
    tags=["AI Generation"],
)


MemberUser = Annotated[
    User,
    Depends(require_roles(UserRole.MEMBER)),
]


def get_ai_service() -> AIService:
    """Provide the AI service through dependency injection."""

    return AIService()


AIServiceDependency = Annotated[
    AIService,
    Depends(get_ai_service),
]


@router.post(
    "/generate",
    response_model=AIDocumentGenerateResponse,
    status_code=status.HTTP_201_CREATED,
)
def generate_document(
    request: AIDocumentGenerateRequest,
    db: DbSession,
    current_user: MemberUser,
    ai_service: AIServiceDependency,
) -> AIDocumentGenerateResponse:
    """Generate and persist a complete AI-powered document."""

    context = dict(request.context)

    if request.description:
        context["description"] = request.description

    # Generate document using the configured AI provider.
    try:
        generated_document = ai_service.generate_document(
            document_type=request.document_type,
            requirements=request.requirements,
            context=context,
        )

    except AIProviderError:
        logger.exception("AI document generation failed.")

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI document generation failed.",
        ) from None

    except Exception:
        logger.exception(
            "Unexpected error during AI document generation."
        )

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI document generation failed.",
        ) from None

    # Validate generated section keys.
    section_keys = [
        section.section_key
        for section in generated_document.sections
    ]

    if len(section_keys) != len(set(section_keys)):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI returned duplicate document sections.",
        )

    # Prepare document record.
    document = Document(
        user_id=current_user.id,
        title=generated_document.title,
        document_type=request.document_type,
        description=request.description,
        status="draft",
    )

    # Persist document, sections, and version history.
    try:
        db.add(document)
        db.flush()

        sections = []

        for position, generated_section in enumerate(
            generated_document.sections,
            start=1,
        ):
            section = DocumentSection(
                document_id=document.id,
                section_key=generated_section.section_key,
                heading=generated_section.heading,
                content=generated_section.content,
                position=position,
            )

            db.add(section)
            sections.append(section)

        db.flush()

        document_snapshot = {
            "title": generated_document.title,
            "document_type": request.document_type,
            "sections": [
                section.model_dump()
                for section in generated_document.sections
            ],
        }

        document_version = DocumentVersion(
            document_id=document.id,
            version_number=1,
            content=json.dumps(
                document_snapshot,
                ensure_ascii=False,
                indent=2,
            ),
            change_summary="Initial AI-generated document",
            created_by=current_user.id,
        )

        db.add(document_version)

        for section in sections:
            section_version = DocumentSectionVersion(
                section_id=section.id,
                version_number=1,
                heading=section.heading,
                content=section.content,
                position=section.position,
                change_summary="Initial AI-generated section",
                created_by=current_user.id,
            )

            db.add(section_version)

        response_data = AIDocumentGenerateResponse(
            document_id=document.id,
            title=document.title,
            document_type=document.document_type,
            status=document.status,
            sections=[
                AIGeneratedSectionResponse.model_validate(section)
                for section in sections
            ],
            version_number=1,
        )

        db.commit()

    except SQLAlchemyError:
        db.rollback()

        logger.exception(
            "Database error while saving an AI-generated document."
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not save the generated document.",
        ) from None

    return response_data
