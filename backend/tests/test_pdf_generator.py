import pymupdf

from io import BytesIO

from pypdf import PdfReader

from app.documents.pdf_generator import generate_pdf
from app.models.document import Document
from app.models.document_section import DocumentSection


def test_generate_pdf_contains_document_content():
    """Verify generated PDF contains title, metadata, and sections."""

    document = Document(
        title="PDF Generation Test",
        document_type="report",
        description="Testing PDF document generation.",
    )

    document.sections = [
        DocumentSection(
            section_key="introduction",
            heading="Introduction",
            content="This is the introduction.",
            position=1,
        ),
        DocumentSection(
            section_key="analysis",
            heading="Analysis",
            content="This is the analysis.",
            position=2,
        ),
    ]

    output = generate_pdf(document)
    reader = PdfReader(output)

    text = "\n".join(
        page.extract_text() or ""
        for page in reader.pages
    )

    assert "PDF Generation Test" in text
    assert "Document Type: report" in text
    assert "Testing PDF document generation." in text
    assert "Introduction" in text
    assert "This is the introduction." in text
    assert "Analysis" in text


def test_generate_pdf_preserves_section_order():
    """Verify PDF sections follow their configured positions."""

    document = Document(
        title="Section Order Test",
        document_type="report",
    )

    document.sections = [
        DocumentSection(
            section_key="conclusion",
            heading="Conclusion",
            content="Final conclusion.",
            position=3,
        ),
        DocumentSection(
            section_key="introduction",
            heading="Introduction",
            content="Initial introduction.",
            position=1,
        ),
        DocumentSection(
            section_key="analysis",
            heading="Analysis",
            content="Detailed analysis.",
            position=2,
        ),
    ]

    output = generate_pdf(document)
    reader = PdfReader(output)

    text = reader.pages[0].extract_text()

    heading_positions = [
        text.index("Introduction"),
        text.index("Analysis"),
        text.index("Conclusion"),
    ]

    assert heading_positions == sorted(heading_positions)


def test_generate_pdf_handles_empty_section_content():
    """Verify empty section content does not break PDF generation."""

    document = Document(
        title="Empty Content Test",
        document_type="report",
    )

    document.sections = [
        DocumentSection(
            section_key="empty",
            heading="Empty Section",
            content="",
            position=1,
        ),
    ]

    output = generate_pdf(document)
    reader = PdfReader(output)

    text = reader.pages[0].extract_text()

    assert "Empty Content Test" in text
    assert "Empty Section" in text


def test_generate_pdf_handles_missing_description():
    """Verify PDF generation works without an optional description."""

    document = Document(
        title="No Description Test",
        document_type="report",
        description=None,
    )

    document.sections = []

    output = generate_pdf(document)
    reader = PdfReader(output)

    text = reader.pages[0].extract_text()

    assert "No Description Test" in text
    assert "Document Type: report" in text


def test_generate_pdf_returns_valid_nonempty_file():
    """Verify generated output is a valid, non-empty PDF file."""

    document = Document(
        title="PDF Validation Test",
        document_type="report",
    )

    document.sections = []

    output = generate_pdf(document)

    assert isinstance(output, BytesIO)
    assert output.getvalue()
    assert output.getvalue().startswith(b"%PDF-")

    output.seek(0)
    reader = PdfReader(output)

    assert len(reader.pages) >= 1
    assert reader.metadata.title == "PDF Validation Test"


def test_generate_pdf_includes_header_and_page_number():
    """Verify PDF includes branded header and automatic page numbering."""

    document = Document(
        title="PDF Header Footer Test",
        document_type="report",
    )

    document.sections = []

    output = generate_pdf(document)
    reader = PdfReader(output)

    text = reader.pages[0].extract_text()

    assert "DOCUFLOW AI" in text
    assert "DOCUMENT EXPORT" in text
    assert "Page 1" in text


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



def test_generate_pdf_supports_bengali_unicode():
    """Verify PDF generation supports Bengali Unicode text."""

    document = Document(
        title="বাংলা PDF পরীক্ষা",
        document_type="প্রতিবেদন",
        description="এটি বাংলা ভাষায় একটি পরীক্ষা।",
    )

    document.sections = [
        DocumentSection(
            section_key="introduction",
            heading="ভূমিকা",
            content="এটি বাংলা ইউনিকোড কনটেন্ট।",
            position=1,
        ),
    ]

    output = generate_pdf(document)

    pdf_document = pymupdf.open(
        stream=output.getvalue(),
        filetype="pdf",
    )

    text = "\n".join(
        page.get_text() or ""
        for page in pdf_document
    )

    pdf_document.close()

    assert "বাংলা PDF পরীক্ষা" in text
    assert "প্রতিবেদন" in text
    assert "ভূমিকা" in text
    assert "বাংলা ইউনিকোড কনটেন্ট" in text
