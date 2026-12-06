# DocuFlow AI

**Evidence-Driven Document Intelligence & Workflow Automation Platform**

DocuFlow AI is an AI-powered document generation and workflow automation platform designed to simplify the creation, management, and export of structured business documents.

The platform combines a Python backend, AI provider integration, document processing, and secure user authentication to provide a foundation for intelligent document workflows.

> **Project Status:** Backend development in progress. Frontend implementation is planned.

---

## Key Features

### Implemented

- **User Authentication** — User registration, login, JWT-based authentication, and profile retrieval.
- **Role-Based Access Control** — Role-aware API access for members, reviewers, and administrators.
- **Document Management** — Create, retrieve, list, and update structured documents.
- **AI Document Generation** — Provider-based AI generation architecture with OpenAI and Google Gemini integration.
- **DOCX Export** — Generate downloadable Word documents.
- **PDF Export** — Generate Unicode-compatible PDF documents, including Bengali text support.
- **Database Migrations** — Schema management using Alembic.
- **Automated Testing** — Backend regression suite with 168 passing tests.

### Planned

- React-based frontend dashboard.
- Interactive document editor.
- AI-assisted document editing workflow.
- Frontend authentication and role-aware interfaces.
- End-to-end frontend/backend integration.

---

## Technology Stack

| Area | Technologies |
|---|---|
| Language | Python 3.11 |
| Backend | FastAPI, Uvicorn |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Validation | Pydantic |
| Authentication | JWT, PyJWT, Argon2 |
| AI Providers | OpenAI, Google Gemini |
| Word Documents | python-docx, docxtpl |
| PDF Processing | Microsoft Edge Headless, PyMuPDF, pypdf |
| Testing | Pytest, HTTPX |
| Dependency Management | pip-tools |
| Planned Frontend | React, TypeScript, Vite, Tailwind CSS |

---

## Project Structure

```text
DocuFlow-AI/
├── backend/
│   ├── app/
│   │   ├── ai/
│   │   │   └── providers/
│   │   ├── api/
│   │   │   └── v1/
│   │   │       └── endpoints/
│   │   ├── core/
│   │   ├── documents/
│   │   │   └── fonts/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── main.py
│   ├── migrations/
│   │   └── versions/
│   ├── tests/
│   ├── requirements.in
│   ├── requirements-lock.txt
│   ├── requirements-dev.in
│   ├── requirements-dev-lock.txt
│   └── INSTALL.md
├── docs/
├── frontend/                 # Planned
├── scripts/
├── storage/
├── templates/
├── .env.example
├── .gitignore
└── README.md
```

---

## Getting Started

### Prerequisites

- Windows 10/11 or a compatible development environment
- Python 3.11
- PostgreSQL
- Microsoft Edge (for PDF generation)
- Git

### 1. Clone the Repository

```bash
git clone <repository-url>
cd DocuFlow-AI
```

### 2. Configure Environment Variables

Copy `.env.example` to `.env` in the project root.

Configure the following values:

- `DATABASE_URL`
- `JWT_SECRET_KEY`
- `AI_PROVIDER`
- `OPENAI_API_KEY` or `GOOGLE_API_KEY`
- `EDGE_BROWSER_PATH`

Use valid local configuration and never commit real credentials or API keys.

### 3. Install Backend Dependencies

Follow the detailed Windows installation instructions:

[Backend Installation Guide](backend/INSTALL.md)

The guide covers virtual environment setup, locked dependencies, SQLAlchemy installation, and verification.

### 4. Apply Database Migrations

From the backend directory:

```bash
python -m alembic upgrade head
```

### 5. Start the Backend

From the backend directory:

```bash
python -m uvicorn app.main:app --reload
```

The API will be available at:

```text
http://127.0.0.1:8000
```

### 6. Explore API Documentation

FastAPI provides interactive API documentation:

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

---

## API Reference

The current API is organized under `/api/v1` for versioned application endpoints.

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/auth/register` | Register a user |
| POST | `/api/v1/auth/login` | Authenticate a user |
| GET | `/api/v1/auth/me` | Retrieve current user profile |
| POST | `/api/v1/documents/` | Create a document |
| GET | `/api/v1/documents/` | List documents |
| GET | `/api/v1/documents/{document_id}` | Retrieve a document |
| PATCH | `/api/v1/documents/{document_id}` | Update a document |
| GET | `/api/v1/documents/{document_id}/export/docx` | Export as DOCX |
| GET | `/api/v1/documents/{document_id}/export/pdf` | Export as PDF |
| POST | `/api/v1/ai/generate` | Generate a document using AI |

### Health Checks

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Application information |
| GET | `/health` | API health status |
| GET | `/health/database` | Database connectivity status |

---

## Running Tests

Run the backend test suite from the `backend` directory:

```bash
python -m pytest -v
```

Latest verified regression result:

```text
168 passed
```

Tests use the dedicated test database configuration. Never run test operations against the main development database.

---

## PDF Generation

DocuFlow AI uses Microsoft Edge in headless mode to render HTML documents into PDF files.

The PDF generation pipeline includes:

- A4 page layout.
- Repeating document headers and page numbers.
- Unicode text rendering.
- Bengali font support using Noto Sans Bengali.
- PDF metadata generation.
- Temporary-file cleanup.

Configure `EDGE_BROWSER_PATH` if Microsoft Edge cannot be discovered automatically.

---

## Security Considerations

- Environment files and secrets must not be committed.
- Passwords are handled using secure password hashing.
- Authentication uses JWT tokens.
- API access is protected through role-aware dependencies.
- Request schemas validate incoming data.
- Document content is HTML-escaped during PDF generation.
- Database testing must use a dedicated test database.

---

## Development Status

DocuFlow AI is being developed incrementally. The backend foundation and core document workflows are implemented. Frontend development is planned.

| Component | Status |
|---|---|
| Backend foundation | Implemented |
| User authentication | Implemented |
| Role-based access control | Implemented |
| Document management API | Implemented |
| AI document generation architecture | Implemented |
| OpenAI and Google Gemini providers | Integrated |
| DOCX generation and export | Implemented |
| PDF generation and export | Implemented |
| Bengali PDF font support | Implemented |
| Database migrations | Implemented |
| Backend automated tests | 168 passing |
| React frontend | Planned |
| Interactive document editor | Planned |
| End-to-end frontend integration | Planned |

---

## License

A project license has not yet been selected. Licensing information will be added before public release.