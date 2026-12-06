
import json
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.ai.exceptions import AIProviderError
from app.ai.schemas import GeneratedDocument, GeneratedSection
from app.api.v1.endpoints import ai as ai_endpoint
from app.core.security import create_access_token
from app.main import app
from app.models.document import Document
from app.models.document_section import DocumentSection
from app.models.document_section_version import DocumentSectionVersion
from app.models.document_version import DocumentVersion
from app.models.user import User


class FakeAIService:
    """Provide controlled AI responses without external API calls."""

    def __init__(
        self,
        result: GeneratedDocument | None = None,
        error: Exception | None = None,
    ):
        self.result = result
        self.error = error

    def generate_document(
        self,
        document_type: str,
        requirements: str,
        context: dict | None = None,
    ) -> GeneratedDocument:
        if self.error:
            raise self.error

        return self.result


@pytest.fixture
def fake_ai_service():
    """Override the AI service dependency for endpoint tests."""

    service = FakeAIService(
        result=GeneratedDocument(
            title="AI Generated Test Document",
            document_type="report",
            sections=[
                GeneratedSection(
                    section_key="introduction",
                    heading="Introduction",
                    content="This is the introduction.",
                ),
                GeneratedSection(
                    section_key="conclusion",
                    heading="Conclusion",
                    content="This is the conclusion.",
                ),
            ],
        )
    )

    app.dependency_overrides[ai_endpoint.get_ai_service] = (
        lambda: service
    )

    yield service

    app.dependency_overrides.pop(
        ai_endpoint.get_ai_service,
        None,
    )


def create_authenticated_user(
    client: TestClient,
) -> tuple[str, str]:
    """Register a test user and return their ID and JWT token."""

    email = f"pytest-ai-{uuid4().hex}@example.com"

    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "AI Test User",
            "password": "Pytest-Password-123!",
        },
    )

    assert response.status_code == 201

    user_data = response.json()

    token = create_access_token(
        subject=user_data["id"],
    )

    return user_data["id"], token


def auth_headers(token: str) -> dict[str, str]:
    """Build authorization headers for AI API requests."""

    return {
        "Authorization": f"Bearer {token}",
    }


def valid_generation_payload() -> dict:
    """Return valid AI document generation input."""

    return {
        "document_type": "report",
        "requirements": (
            "Generate a professional project progress report."
        ),
        "description": "A test project report",
        "context": {
            "organization": "Test Organization",
        },
    }


def test_generate_document_success(
    client: TestClient,
    db_session,
    fake_ai_service: FakeAIService,
):
    """Verify successful generation and database persistence."""

    user_id, token = create_authenticated_user(client)

    response = client.post(
        "/api/v1/ai/generate",
        headers=auth_headers(token),
        json=valid_generation_payload(),
    )

    assert response.status_code == 201

    data = response.json()

    assert data["title"] == "AI Generated Test Document"
    assert data["document_type"] == "report"
    assert data["status"] == "draft"
    assert data["version_number"] == 1
    assert len(data["sections"]) == 2

    document_id = UUID(data["document_id"])

    document = db_session.scalar(
        select(Document).where(
            Document.id == document_id
        )
    )

    assert document is not None
    assert str(document.user_id) == user_id
    assert document.description == "A test project report"

    sections = db_session.scalars(
        select(DocumentSection)
        .where(
            DocumentSection.document_id == document_id
        )
        .order_by(DocumentSection.position)
    ).all()

    assert len(sections) == 2
    assert sections[0].position == 1
    assert sections[1].position == 2

    document_versions = db_session.scalars(
        select(DocumentVersion).where(
            DocumentVersion.document_id == document_id
        )
    ).all()

    assert len(document_versions) == 1
    assert document_versions[0].version_number == 1

    snapshot = json.loads(
        document_versions[0].content
    )

    assert snapshot["title"] == "AI Generated Test Document"
    assert len(snapshot["sections"]) == 2

    section_versions = db_session.scalars(
        select(DocumentSectionVersion).where(
            DocumentSectionVersion.section_id.in_(
                [section.id for section in sections]
            )
        )
    ).all()

    assert len(section_versions) == 2
    assert all(
        version.version_number == 1
        for version in section_versions
    )


def test_generate_document_without_authentication(
    client: TestClient,
    fake_ai_service: FakeAIService,
):
    """Verify that unauthenticated generation is rejected."""

    response = client.post(
        "/api/v1/ai/generate",
        json=valid_generation_payload(),
    )

    assert response.status_code == 401


def test_generate_document_rejects_non_member_role(
    client: TestClient,
    db_session,
    fake_ai_service: FakeAIService,
):
    """Verify that non-member roles cannot generate documents."""

    user_id, token = create_authenticated_user(client)

    user = db_session.get(User, UUID(user_id))

    assert user is not None

    user.role = "reviewer"
    db_session.flush()

    response = client.post(
        "/api/v1/ai/generate",
        headers=auth_headers(token),
        json=valid_generation_payload(),
    )

    assert response.status_code == 403


def test_generate_document_rejects_inactive_user(
    client: TestClient,
    db_session,
    fake_ai_service: FakeAIService,
):
    """Verify that inactive users cannot generate documents."""

    user_id, token = create_authenticated_user(client)

    user = db_session.get(User, UUID(user_id))

    assert user is not None

    user.is_active = False
    db_session.flush()

    response = client.post(
        "/api/v1/ai/generate",
        headers=auth_headers(token),
        json=valid_generation_payload(),
    )

    assert response.status_code == 403



def test_generate_document_handles_ai_provider_error(
    client: TestClient,
    db_session,
    fake_ai_service: FakeAIService,
):
    """Verify safe handling of AI provider failures."""

    fake_ai_service.error = AIProviderError(
        "Simulated provider failure."
    )

    user_id, token = create_authenticated_user(client)

    response = client.post(
        "/api/v1/ai/generate",
        headers=auth_headers(token),
        json=valid_generation_payload(),
    )

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "AI document generation failed."
    )

    document = db_session.scalar(
        select(Document).where(
            Document.user_id == UUID(user_id)
        )
    )

    assert document is None


def test_generate_document_handles_unexpected_error(
    client: TestClient,
    db_session,
    fake_ai_service: FakeAIService,
):
    """Verify unexpected AI errors are handled safely."""

    fake_ai_service.error = RuntimeError(
        "Internal database connection details."
    )

    user_id, token = create_authenticated_user(client)

    response = client.post(
        "/api/v1/ai/generate",
        headers=auth_headers(token),
        json=valid_generation_payload(),
    )

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "AI document generation failed."
    )

    assert "Internal database connection details." not in (
        response.text
    )

    document = db_session.scalar(
        select(Document).where(
            Document.user_id == UUID(user_id)
        )
    )

    assert document is None


def test_generate_document_rolls_back_on_database_error(
    client: TestClient,
    db_session,
    fake_ai_service: FakeAIService,
    monkeypatch,
):
    """Verify database changes are rolled back on commit failure."""

    user_id, token = create_authenticated_user(client)

    def simulate_commit_failure():
        raise SQLAlchemyError("Simulated database failure.")

    monkeypatch.setattr(
        db_session,
        "commit",
        simulate_commit_failure,
    )

    response = client.post(
        "/api/v1/ai/generate",
        headers=auth_headers(token),
        json=valid_generation_payload(),
    )

    assert response.status_code == 500
    assert response.json()["detail"] == (
        "Could not save the generated document."
    )

    document = db_session.scalar(
        select(Document).where(
            Document.user_id == UUID(user_id)
        )
    )

    assert document is None

    sections = db_session.scalars(
        select(DocumentSection).where(
            DocumentSection.document_id.in_(
                select(Document.id).where(
                    Document.user_id == UUID(user_id)
                )
            )
        )
    ).all()

    assert sections == []

    document_versions = db_session.scalars(
        select(DocumentVersion).where(
            DocumentVersion.document_id.in_(
                select(Document.id).where(
                    Document.user_id == UUID(user_id)
                )
            )
        )
    ).all()

    assert document_versions == []

    section_versions = db_session.scalars(
        select(DocumentSectionVersion).where(
            DocumentSectionVersion.section_id.in_(
                select(DocumentSection.id).where(
                    DocumentSection.document_id.in_(
                        select(Document.id).where(
                            Document.user_id == UUID(user_id)
                        )
                    )
                )
            )
        )
    ).all()

    assert section_versions == []

def test_generate_document_rejects_duplicate_sections(
    client: TestClient,
    db_session,
    fake_ai_service: FakeAIService,
):
    """Verify duplicate section keys are rejected."""

    fake_ai_service.result = GeneratedDocument(
        title="Duplicate Section Test",
        document_type="report",
        sections=[
            GeneratedSection(
                section_key="introduction",
                heading="Introduction",
                content="First section.",
            ),
            GeneratedSection(
                section_key="introduction",
                heading="Another Introduction",
                content="Duplicate section.",
            ),
        ],
    )

    user_id, token = create_authenticated_user(client)

    response = client.post(
        "/api/v1/ai/generate",
        headers=auth_headers(token),
        json=valid_generation_payload(),
    )

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "AI returned duplicate document sections."
    )

    document = db_session.scalar(
        select(Document).where(
            Document.user_id == UUID(user_id)
        )
    )

    assert document is None
