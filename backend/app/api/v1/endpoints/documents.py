import re
import logging
from math import ceil
from typing import Annotated, NoReturn
from uuid import UUID
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import selectinload
from app.documents.pdf_generator import generate_pdf
from app.documents.docx_generator import generate_docx

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.dependencies import (
    DbSession,
    require_roles,
)
from app.core.roles import UserRole
from app.models.document import Document
from app.models.user import User
from app.schemas.document import (
    DocumentCreate,
    DocumentListResponse,
    DocumentResponse,
    DocumentUpdate,
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
)


MemberUser = Annotated[
    User,
    Depends(require_roles(UserRole.MEMBER)),
]


def handle_database_error(
    db: Session,
    operation: str,
) -> NoReturn:
    """Rollback failed transactions and return a safe server error."""

    db.rollback()

    logger.exception(
        "Database error while %s.",
        operation,
    )

    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="A database error occurred.",
    ) from None


@router.post(
    "/",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_document(
    document_data: DocumentCreate,
    db: DbSession,
    current_user: MemberUser,
) -> Document:
    """Create a new document owned by the authenticated member."""

    document = Document(
        user_id=current_user.id,
        title=document_data.title,
        document_type=document_data.document_type,
        description=document_data.description,
        status="draft",
    )

    try:
        db.add(document)
        db.commit()
        db.refresh(document)
    except SQLAlchemyError:
        handle_database_error(
            db,
            "creating a document",
        )

    return document


@router.get(
    "/",
    response_model=DocumentListResponse,
    status_code=status.HTTP_200_OK,
)
def list_documents(
    db: DbSession,
    current_user: MemberUser,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
) -> DocumentListResponse:
    """Return a paginated list of the authenticated member's documents."""

    base_query = select(Document).where(
        Document.user_id == current_user.id
    )

    try:
        total = db.scalar(
            select(func.count()).select_from(
                base_query.subquery()
            )
        ) or 0

        documents = db.scalars(
            base_query
            .order_by(Document.created_at.desc(), Document.id)
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()

    except SQLAlchemyError:
        handle_database_error(
            db,
            "listing documents",
        )

    return DocumentListResponse(
        items=documents,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=ceil(total / page_size) if total else 0,
    )


@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
    status_code=status.HTTP_200_OK,
)
def get_document(
    document_id: UUID,
    db: DbSession,
    current_user: MemberUser,
) -> Document:
    """Return a document owned by the authenticated member."""

    try:
        document = db.scalar(
            select(Document).where(
                Document.id == document_id,
                Document.user_id == current_user.id,
            )
        )
    except SQLAlchemyError:
        handle_database_error(
            db,
            "retrieving a document",
        )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    return document


@router.patch(
    "/{document_id}",
    response_model=DocumentResponse,
    status_code=status.HTTP_200_OK,
)
def update_document(
    document_id: UUID,
    document_data: DocumentUpdate,
    db: DbSession,
    current_user: MemberUser,
) -> Document:
    """Update a document owned by the authenticated member."""

    try:
        document = db.scalar(
            select(Document).where(
                Document.id == document_id,
                Document.user_id == current_user.id,
            )
        )
    except SQLAlchemyError:
        handle_database_error(
            db,
            "retrieving a document for update",
        )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    update_data = document_data.model_dump(
        exclude_unset=True,
    )

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No document fields were provided for update.",
        )

    for field, value in update_data.items():
        setattr(document, field, value)

    try:
        db.commit()
        db.refresh(document)
    except SQLAlchemyError:
        handle_database_error(
            db,
            "updating a document",
        )

    return document



@router.get(
    "/{document_id}/export/docx",
    status_code=status.HTTP_200_OK,
)
def export_document_as_docx(
    document_id: UUID,
    db: DbSession,
    current_user: MemberUser,
) -> StreamingResponse:
    """Export an owned document as a downloadable DOCX file."""

    try:
        document = db.scalar(
            select(Document)
            .options(selectinload(Document.sections))
            .where(
                Document.id == document_id,
                Document.user_id == current_user.id,
            )
        )
    except SQLAlchemyError:
        handle_database_error(
            db,
            "retrieving a document for DOCX export",
        )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    try:
        output = generate_docx(document)

    except Exception:
        logger.exception(
            "DOCX generation failed for document %s.",
            document_id,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not generate the DOCX document.",
        ) from None

    safe_filename = re.sub(
        r"[^A-Za-z0-9._-]+",
        "_",
        document.title,
    ).strip("._")

    safe_filename = (safe_filename or "document")[:100]

    return StreamingResponse(
        output,
        media_type=(
            "application/vnd.openxmlformats-officedocument."
            "wordprocessingml.document"
        ),
        headers={
            "Content-Disposition": (
                f'attachment; filename="{safe_filename}.docx"'
            ),
        },
    )


@router.get(
    "/{document_id}/export/pdf",
    status_code=status.HTTP_200_OK,
)
def export_document_as_pdf(
    document_id: UUID,
    db: DbSession,
    current_user: MemberUser,
) -> StreamingResponse:
    """Export an owned document as a downloadable PDF file."""

    try:
        document = db.scalar(
            select(Document)
            .options(selectinload(Document.sections))
            .where(
                Document.id == document_id,
                Document.user_id == current_user.id,
            )
        )
    except SQLAlchemyError:
        handle_database_error(
            db,
            "retrieving a document for PDF export",
        )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    try:
        output = generate_pdf(document)

    except Exception:
        logger.exception(
            "PDF generation failed for document %s.",
            document_id,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not generate the PDF document.",
        ) from None

    safe_filename = re.sub(
        r"[^A-Za-z0-9._-]+",
        "_",
        document.title,
    ).strip("._")

    safe_filename = (safe_filename or "document")[:100]

    return StreamingResponse(
        output,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{safe_filename}.pdf"'
            ),
        },
    )


