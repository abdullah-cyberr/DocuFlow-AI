import pytest
from io import BytesIO

from docx import Document as WordDocument
from pypdf import PdfReader
from uuid import uuid4
from sqlalchemy import select

from app.models.document import Document
from app.models.document_section import DocumentSection
from app.documents.pdf_generator import generate_pdf

from fastapi.testclient import TestClient

from app.core.security import create_access_token
from sqlalchemy.exc import SQLAlchemyError
from uuid import UUID, uuid4

from app.models.user import User


def create_authenticated_user(
    client: TestClient,
) -> tuple[str, str]:
    """Register a test user and return their ID and JWT token."""

    email = f"pytest-doc-{uuid4().hex}@example.com"

    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Document Test User",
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
    """Build authorization headers for document API requests."""

    return {
        "Authorization": f"Bearer {token}",
    }


def create_test_document(
    client: TestClient,
    token: str,
    title: str = "Test Document",
) -> dict:
    """Create a document and return its response data."""

    response = client.post(
        "/api/v1/documents/",
        headers=auth_headers(token),
        json={
            "title": title,
            "document_type": "report",
            "description": "Document API test",
        },
    )

    assert response.status_code == 201

    return response.json()


def test_create_document(client: TestClient):
    """Verify that an authenticated user can create a document."""

    user_id, token = create_authenticated_user(client)

    response = client.post(
        "/api/v1/documents/",
        headers=auth_headers(token),
        json={
            "title": "Annual Report",
            "document_type": "report",
            "description": "Annual financial report",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["title"] == "Annual Report"
    assert data["document_type"] == "report"
    assert data["description"] == "Annual financial report"
    assert data["status"] == "draft"
    assert data["user_id"] == user_id
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


def test_create_document_without_description(client: TestClient):
    """Verify that an omitted description defaults to None."""

    _, token = create_authenticated_user(client)

    response = client.post(
        "/api/v1/documents/",
        headers=auth_headers(token),
        json={
            "title": "Document Without Description",
            "document_type": "report",
        },
    )

    assert response.status_code == 201
    assert response.json()["description"] is None


@pytest.mark.parametrize(
    "description",
    [
        "",
        "   ",
        "\t\n",
    ],
)
def test_create_document_normalizes_empty_description(
    client: TestClient,
    description: str,
):
    """Verify that empty descriptions are normalized to None."""

    _, token = create_authenticated_user(client)

    response = client.post(
        "/api/v1/documents/",
        headers=auth_headers(token),
        json={
            "title": "Description Validation Test",
            "document_type": "report",
            "description": description,
        },
    )

    assert response.status_code == 201
    assert response.json()["description"] is None


def test_create_document_trims_description(client: TestClient):
    """Verify that surrounding description whitespace is removed."""

    _, token = create_authenticated_user(client)

    response = client.post(
        "/api/v1/documents/",
        headers=auth_headers(token),
        json={
            "title": "Description Trim Test",
            "document_type": "report",
            "description": "  Quarterly Report  ",
        },
    )

    assert response.status_code == 201
    assert response.json()["description"] == "Quarterly Report"


@pytest.mark.parametrize(
    "description",
    [
        "",
        "   ",
        "\t\n",
    ],
)
def test_update_document_normalizes_empty_description(
    client: TestClient,
    description: str,
):
    """Verify that empty descriptions clear the existing description."""

    _, token = create_authenticated_user(client)

    document = create_test_document(client, token)

    response = client.patch(
        f"/api/v1/documents/{document['id']}",
        headers=auth_headers(token),
        json={
            "description": description,
        },
    )

    assert response.status_code == 200
    assert response.json()["description"] is None


def test_update_document_trims_description(client: TestClient):
    """Verify that surrounding description whitespace is removed on update."""

    _, token = create_authenticated_user(client)

    document = create_test_document(client, token)

    response = client.patch(
        f"/api/v1/documents/{document['id']}",
        headers=auth_headers(token),
        json={
            "description": "  Updated Project Report  ",
        },
    )

    assert response.status_code == 200
    assert response.json()["description"] == "Updated Project Report"


def test_create_document_accepts_long_description(client: TestClient):
    """Verify that long descriptions are accepted without an arbitrary limit."""

    _, token = create_authenticated_user(client)

    long_description = "A" * 10000

    response = client.post(
        "/api/v1/documents/",
        headers=auth_headers(token),
        json={
            "title": "Long Description Test",
            "document_type": "report",
            "description": long_description,
        },
    )

    assert response.status_code == 201
    assert response.json()["description"] == long_description



def test_create_document_without_authentication(
    client: TestClient,
):
    """Verify that unauthenticated document creation is rejected."""

    response = client.post(
        "/api/v1/documents/",
        json={
            "title": "Unauthorized Document",
            "document_type": "report",
        },
    )

    assert response.status_code == 401


def test_create_document_rejects_privileged_fields(
    client: TestClient,
):
    """Verify that clients cannot assign ownership or document status."""

    _, token = create_authenticated_user(client)

    response = client.post(
        "/api/v1/documents/",
        headers=auth_headers(token),
        json={
            "title": "Injected Document",
            "document_type": "report",
            "user_id": str(uuid4()),
            "status": "approved",
        },
    )

    assert response.status_code == 422


def test_list_documents(client: TestClient):
    """Verify that an authenticated user can list their documents."""

    _, token = create_authenticated_user(client)

    create_test_document(client, token, "Document One")
    create_test_document(client, token, "Document Two")

    response = client.get(
        "/api/v1/documents/",
        headers=auth_headers(token),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 2
    assert len(data["items"]) == 2
    assert data["page"] == 1
    assert data["page_size"] == 10
    assert data["total_pages"] == 1


def test_list_documents_pagination(client: TestClient):
    """Verify that document pagination returns the correct page."""

    _, token = create_authenticated_user(client)

    for index in range(3):
        create_test_document(
            client,
            token,
            f"Pagination Document {index}",
        )

    response = client.get(
        "/api/v1/documents/?page=1&page_size=2",
        headers=auth_headers(token),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 3
    assert len(data["items"]) == 2
    assert data["page"] == 1
    assert data["page_size"] == 2
    assert data["total_pages"] == 2


def test_list_documents_rejects_invalid_pagination(
    client: TestClient,
):
    """Verify that invalid pagination parameters are rejected."""

    _, token = create_authenticated_user(client)

    response = client.get(
        "/api/v1/documents/?page=0&page_size=101",
        headers=auth_headers(token),
    )

    assert response.status_code == 422


def test_users_can_only_list_their_own_documents(
    client: TestClient,
):
    """Verify that document listings are restricted to their owners."""

    first_user_id, first_token = create_authenticated_user(client)
    second_user_id, second_token = create_authenticated_user(client)

    first_document = create_test_document(
        client,
        first_token,
        "First User Document",
    )

    create_test_document(
        client,
        second_token,
        "Second User Document",
    )

    response = client.get(
        "/api/v1/documents/",
        headers=auth_headers(first_token),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1
    assert data["items"][0]["id"] == first_document["id"]
    assert data["items"][0]["user_id"] == first_user_id
    assert data["items"][0]["user_id"] != second_user_id


def test_get_document(client: TestClient):
    """Verify that an owner can retrieve their document."""

    _, token = create_authenticated_user(client)

    document = create_test_document(client, token)

    response = client.get(
        f"/api/v1/documents/{document['id']}",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert response.json()["id"] == document["id"]


def test_user_cannot_access_another_users_document(
    client: TestClient,
):
    """Verify that another user's document returns 404."""

    _, first_token = create_authenticated_user(client)
    _, second_token = create_authenticated_user(client)

    document = create_test_document(
        client,
        first_token,
    )

    response = client.get(
        f"/api/v1/documents/{document['id']}",
        headers=auth_headers(second_token),
    )

    assert response.status_code == 404


def test_get_nonexistent_document(client: TestClient):
    """Verify that nonexistent documents return 404."""

    _, token = create_authenticated_user(client)

    response = client.get(
        f"/api/v1/documents/{uuid4()}",
        headers=auth_headers(token),
    )

    assert response.status_code == 404


def test_update_document(client: TestClient):
    """Verify that an owner can partially update a document."""

    _, token = create_authenticated_user(client)

    document = create_test_document(client, token)

    response = client.patch(
        f"/api/v1/documents/{document['id']}",
        headers=auth_headers(token),
        json={
            "title": "Updated Document Title",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["title"] == "Updated Document Title"
    assert data["document_type"] == "report"
    assert data["description"] == "Document API test"
    assert data["status"] == "draft"


def test_update_document_accepts_long_description(
    client: TestClient,
):
    """Verify that long descriptions are accepted during updates."""

    _, token = create_authenticated_user(client)

    document = create_test_document(client, token)

    long_description = "A" * 10000

    response = client.patch(
        f"/api/v1/documents/{document['id']}",
        headers=auth_headers(token),
        json={
            "description": long_description,
        },
    )

    assert response.status_code == 200
    assert response.json()["description"] == long_description


@pytest.mark.parametrize(
    "field,value",
    [
        ("status", "approved"),
        ("user_id", str(uuid4())),
    ],
)
def test_update_document_rejects_privileged_fields(
    client: TestClient,
    field: str,
    value: str,
):
    """Verify that clients cannot modify privileged document fields."""

    _, token = create_authenticated_user(client)

    document = create_test_document(client, token)

    response = client.patch(
        f"/api/v1/documents/{document['id']}",
        headers=auth_headers(token),
        json={
            field: value,
        },
    )

    assert response.status_code == 422



def test_update_document_allows_null_description(
    client: TestClient,
):
    """Verify that an optional description can be cleared."""

    _, token = create_authenticated_user(client)

    document = create_test_document(client, token)

    response = client.patch(
        f"/api/v1/documents/{document['id']}",
        headers=auth_headers(token),
        json={
            "description": None,
        },
    )

    assert response.status_code == 200
    assert response.json()["description"] is None


def test_update_document_rejects_null_title(
    client: TestClient,
):
    """Verify that required document fields cannot be set to null."""

    _, token = create_authenticated_user(client)

    document = create_test_document(client, token)

    response = client.patch(
        f"/api/v1/documents/{document['id']}",
        headers=auth_headers(token),
        json={
            "title": None,
        },
    )

    assert response.status_code == 422


def test_update_document_rejects_empty_payload(
    client: TestClient,
):
    """Verify that an empty update request returns 400."""

    _, token = create_authenticated_user(client)

    document = create_test_document(client, token)

    response = client.patch(
        f"/api/v1/documents/{document['id']}",
        headers=auth_headers(token),
        json={},
    )

    assert response.status_code == 400


def test_user_cannot_update_another_users_document(
    client: TestClient,
):
    """Verify that another user cannot modify a document."""

    _, first_token = create_authenticated_user(client)
    _, second_token = create_authenticated_user(client)

    document = create_test_document(
        client,
        first_token,
    )

    response = client.patch(
        f"/api/v1/documents/{document['id']}",
        headers=auth_headers(second_token),
        json={
            "title": "Unauthorized Modification",
        },
    )

    assert response.status_code == 404
def test_create_document_handles_database_error(
    client: TestClient,
    db_session,
    monkeypatch,
):
    """Verify database failures are handled safely and rolled back."""

    _, token = create_authenticated_user(client)

    def simulate_database_failure():
        raise SQLAlchemyError(
            "Sensitive database connection details"
        )

    monkeypatch.setattr(
        db_session,
        "commit",
        simulate_database_failure,
    )

    response = client.post(
        "/api/v1/documents/",
        headers=auth_headers(token),
        json={
            "title": "Failed Document",
            "document_type": "report",
        },
    )

    assert response.status_code == 500

    assert response.json() == {
        "detail": "A database error occurred."
    }

    assert "Sensitive database connection details" not in response.text

    list_response = client.get(
        "/api/v1/documents/",
        headers=auth_headers(token),
    )

    assert list_response.status_code == 200
    assert list_response.json()["total"] == 0


def test_list_documents_handles_database_error(
    client: TestClient,
    db_session,
    monkeypatch,
):
    """Verify document listing handles database failures safely."""

    _, token = create_authenticated_user(client)

    original_scalar = db_session.scalar
    call_count = 0

    def simulate_database_failure(*args, **kwargs):
        nonlocal call_count
        call_count += 1

        # Allow authentication query; fail the document count query.
        if call_count == 2:
            raise SQLAlchemyError(
                "Sensitive database query details"
            )

        return original_scalar(*args, **kwargs)

    monkeypatch.setattr(
        db_session,
        "scalar",
        simulate_database_failure,
    )

    response = client.get(
        "/api/v1/documents/",
        headers=auth_headers(token),
    )

    assert response.status_code == 500

    assert response.json() == {
        "detail": "A database error occurred."
    }

    assert "Sensitive database query details" not in response.text


def test_update_document_handles_database_error(
    client: TestClient,
    db_session,
    monkeypatch,
):
    """Verify document updates handle database failures safely."""

    _, token = create_authenticated_user(client)

    document = create_test_document(
        client,
        token,
    )

    def simulate_database_failure():
        raise SQLAlchemyError(
            "Sensitive database update details"
        )

    monkeypatch.setattr(
        db_session,
        "commit",
        simulate_database_failure,
    )

    response = client.patch(
        f"/api/v1/documents/{document['id']}",
        headers=auth_headers(token),
        json={
            "title": "Failed Update",
        },
    )

    assert response.status_code == 500

    assert response.json() == {
        "detail": "A database error occurred."
    }

    assert "Sensitive database update details" not in response.text
@pytest.mark.parametrize(
    "role",
    ["reviewer", "admin"],
)
def test_non_member_roles_cannot_access_document_endpoints(
    client,
    db_session,
    role,
):
    """Verify reviewers and admins cannot access member document endpoints."""

    user_id, token = create_authenticated_user(client)

    user = db_session.get(User, UUID(user_id))
    assert user is not None

    user.role = role
    db_session.flush()

    headers = auth_headers(token)

    responses = [
        client.post(
            "/api/v1/documents/",
            headers=headers,
            json={
                "title": "Restricted Document",
                "document_type": "report",
            },
        ),
        client.get(
            "/api/v1/documents/",
            headers=headers,
        ),
        client.get(
            f"/api/v1/documents/{uuid4()}",
            headers=headers,
        ),
        client.patch(
            f"/api/v1/documents/{uuid4()}",
            headers=headers,
            json={"title": "Unauthorized Update"},
        ),
    ]

    assert [response.status_code for response in responses] == [
        403,
        403,
        403,
        403,
    ]


def test_create_document_strips_surrounding_whitespace(client: TestClient):
    """Verify create requests trim title and document type."""

    _, token = create_authenticated_user(client)

    response = client.post(
        "/api/v1/documents/",
        headers=auth_headers(token),
        json={
            "title": "  Annual Report  ",
            "document_type": "  report  ",
        },
    )

    assert response.status_code == 201

    data = response.json()
    assert data["title"] == "Annual Report"
    assert data["document_type"] == "report"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("title", "   "),
        ("document_type", "   "),
    ],
)
def test_create_document_rejects_whitespace_only_required_fields(
    client: TestClient,
    field: str,
    value: str,
):
    """Verify create requests reject whitespace-only required fields."""

    _, token = create_authenticated_user(client)

    response = client.post(
        "/api/v1/documents/",
        headers=auth_headers(token),
        json={
            "title": "Valid Title",
            "document_type": "report",
            field: value,
        },
    )

    assert response.status_code == 422


def test_update_document_strips_surrounding_whitespace(client: TestClient):
    """Verify update requests trim title and document type."""

    _, token = create_authenticated_user(client)
    document = create_test_document(client, token)

    response = client.patch(
        f"/api/v1/documents/{document['id']}",
        headers=auth_headers(token),
        json={
            "title": "  Updated Report  ",
            "document_type": "  proposal  ",
        },
    )

    assert response.status_code == 200

    data = response.json()
    assert data["title"] == "Updated Report"
    assert data["document_type"] == "proposal"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("title", "   "),
        ("document_type", "   "),
    ],
)
def test_update_document_rejects_whitespace_only_required_fields(
    client: TestClient,
    field: str,
    value: str,
):
    """Verify update requests reject whitespace-only required fields."""

    _, token = create_authenticated_user(client)
    document = create_test_document(client, token)

    response = client.patch(
        f"/api/v1/documents/{document['id']}",
        headers=auth_headers(token),
        json={field: value},
    )

    assert response.status_code == 422

def test_list_documents_returns_empty_result_for_out_of_range_page(
    client: TestClient,
):
    """Verify that an out-of-range page returns an empty result."""

    _, token = create_authenticated_user(client)
    create_test_document(client, token)

    response = client.get(
        "/api/v1/documents/?page=5&page_size=1",
        headers=auth_headers(token),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["items"] == []
    assert data["total"] == 1
    assert data["page"] == 5
    assert data["page_size"] == 1
    assert data["total_pages"] == 1


def test_list_documents_returns_empty_result_when_user_has_no_documents(
    client: TestClient,
):
    """Verify pagination works when the user has no documents."""

    _, token = create_authenticated_user(client)

    response = client.get(
        "/api/v1/documents/",
        headers=auth_headers(token),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["items"] == []
    assert data["total"] == 0
    assert data["page"] == 1
    assert data["page_size"] == 10
    assert data["total_pages"] == 0


def test_list_documents_supports_maximum_page_size(
    client: TestClient,
):
    """Verify that the maximum allowed page size is accepted."""

    _, token = create_authenticated_user(client)

    response = client.get(
        "/api/v1/documents/?page=1&page_size=100",
        headers=auth_headers(token),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["items"] == []
    assert data["total"] == 0
    assert data["page_size"] == 100
    assert data["total_pages"] == 0

def test_list_documents_uses_consistent_order_for_equal_timestamps(
    client: TestClient,
    db_session,
):
    """Verify document ordering remains deterministic for equal timestamps."""

    user_id, token = create_authenticated_user(client)

    created_documents = [
        create_test_document(
            client,
            token,
            f"Sorting Document {index}",
        )
        for index in range(3)
    ]

    documents = db_session.scalars(
        select(Document).where(
            Document.user_id == UUID(user_id)
        )
    ).all()

    assert len(documents) == 3

    # Give all documents the same timestamp to test the ID tie-breaker.
    shared_timestamp = documents[0].created_at

    for document in documents:
        document.created_at = shared_timestamp

    db_session.flush()

    expected_ids = sorted(
        document["id"] for document in created_documents
    )

    response = client.get(
        "/api/v1/documents/?page=1&page_size=10",
        headers=auth_headers(token),
    )

    assert response.status_code == 200

    actual_ids = [
        item["id"] for item in response.json()["items"]
    ]

    assert actual_ids == expected_ids


def test_export_document_as_docx(client: TestClient):
    """Verify an authenticated owner can download a valid DOCX file."""

    _, token = create_authenticated_user(client)

    document = create_test_document(
        client,
        token,
        title="DOCX Export Test",
    )

    response = client.get(
        f"/api/v1/documents/{document['id']}/export/docx",
        headers=auth_headers(token),
    )

    assert response.status_code == 200

    assert response.headers["content-type"].startswith(
        "application/vnd.openxmlformats-officedocument."
    )

    assert "attachment" in response.headers["content-disposition"]
    assert response.headers["content-disposition"].endswith(
        '"DOCX_Export_Test.docx"'
    )

    generated_document = WordDocument(
        BytesIO(response.content)
    )

    paragraphs = [
        paragraph.text
        for paragraph in generated_document.paragraphs
    ]

    assert "DOCX Export Test" in paragraphs


def test_user_cannot_export_another_users_document(
    client: TestClient,
):
    """Verify users cannot export documents owned by others."""

    _, owner_token = create_authenticated_user(client)

    document = create_test_document(
        client,
        owner_token,
        title="Private Document",
    )

    _, another_user_token = create_authenticated_user(client)

    response = client.get(
        f"/api/v1/documents/{document['id']}/export/docx",
        headers=auth_headers(another_user_token),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Document not found."


def test_export_document_requires_authentication(
    client: TestClient,
):
    """Verify unauthenticated users cannot export documents."""

    response = client.get(
        "/api/v1/documents/00000000-0000-0000-0000-000000000001/export/docx"
    )

    assert response.status_code == 401


def test_export_document_as_pdf(client: TestClient):
    """Verify an authenticated owner can download a valid PDF file."""

    _, token = create_authenticated_user(client)

    document = create_test_document(
        client,
        token,
        title="PDF Export Test",
    )

    response = client.get(
        f"/api/v1/documents/{document['id']}/export/pdf",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/pdf")

    assert "attachment" in response.headers["content-disposition"]
    assert response.headers["content-disposition"].endswith(
        '"PDF_Export_Test.pdf"'
    )

    assert response.content.startswith(b"%PDF-")

    reader = PdfReader(BytesIO(response.content))

    text = "\n".join(
        page.extract_text() or ""
        for page in reader.pages
    )

    assert "PDF Export Test" in text


def test_user_cannot_export_another_users_document_as_pdf(
    client: TestClient,
):
    """Verify users cannot export PDFs of documents owned by others."""

    _, owner_token = create_authenticated_user(client)

    document = create_test_document(
        client,
        owner_token,
        title="Private PDF Document",
    )

    _, another_user_token = create_authenticated_user(client)

    response = client.get(
        f"/api/v1/documents/{document['id']}/export/pdf",
        headers=auth_headers(another_user_token),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Document not found."


def test_export_document_as_pdf_requires_authentication(
    client: TestClient,
):
    """Verify unauthenticated users cannot export PDF documents."""

    response = client.get(
        "/api/v1/documents/00000000-0000-0000-0000-000000000001/export/pdf"
    )

    assert response.status_code == 401


def test_generate_pdf_adds_page_numbers_to_multiple_pages():
    """Verify automatic page numbering across multiple PDF pages."""

    document = Document(
        title="Multi Page PDF Test",
        document_type="report",
    )

    document.sections = [
        DocumentSection(
            section_key="long_content",
            heading="Long Content",
            content="\n".join(
                f"This is paragraph number {index}. "
                "Testing multi-page PDF generation."
                for index in range(1, 101)
            ),
            position=1,
        ),
    ]

    output = generate_pdf(document)
    reader = PdfReader(output)

    assert len(reader.pages) >= 2

    first_page_text = reader.pages[0].extract_text()
    second_page_text = reader.pages[1].extract_text()

    assert "Page 1" in first_page_text
    assert "Page 2" in second_page_text
