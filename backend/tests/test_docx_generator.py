
from io import BytesIO

from docx import Document as WordDocument

from app.documents.docx_generator import generate_docx
from app.models.document import Document
from app.models.document_section import DocumentSection


def test_generate_docx_contains_document_content():
    """Verify generated DOCX contains all document information."""

    document = Document(
        title="Project Proposal",
        document_type="proposal",
        description="A sample project description.",
    )

    document.sections = [
        DocumentSection(
            section_key="introduction",
            heading="Introduction",
            content="This is the introduction.",
            position=1,
        ),
        DocumentSection(
            section_key="objectives",
            heading="Objectives",
            content="Project objective one.",
            position=2,
        ),
    ]

    output = generate_docx(document)

    assert isinstance(output, BytesIO)

    generated_document = WordDocument(output)

    paragraphs = [
        paragraph.text
        for paragraph in generated_document.paragraphs
    ]

    assert "Project Proposal" in paragraphs
    assert "Document Type: proposal" in paragraphs
    assert "A sample project description." in paragraphs
    assert "Introduction" in paragraphs
    assert "This is the introduction." in paragraphs
    assert "Objectives" in paragraphs
    assert "Project objective one." in paragraphs


def test_generate_docx_preserves_section_order():
    """Verify sections are exported according to their position."""

    document = Document(
        title="Ordering Test",
        document_type="report",
    )

    document.sections = [
        DocumentSection(
            section_key="conclusion",
            heading="Conclusion",
            content="Final section.",
            position=3,
        ),
        DocumentSection(
            section_key="introduction",
            heading="Introduction",
            content="First section.",
            position=1,
        ),
        DocumentSection(
            section_key="analysis",
            heading="Analysis",
            content="Middle section.",
            position=2,
        ),
    ]

    output = generate_docx(document)
    generated_document = WordDocument(output)

    paragraphs = [
        paragraph.text
        for paragraph in generated_document.paragraphs
    ]

    heading_positions = [
        paragraphs.index("Introduction"),
        paragraphs.index("Analysis"),
        paragraphs.index("Conclusion"),
    ]

    assert heading_positions == sorted(heading_positions)



def test_generate_docx_handles_empty_section_content():
    """Verify empty section content does not break DOCX generation."""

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

    output = generate_docx(document)

    generated_document = WordDocument(output)

    paragraphs = [
        paragraph.text
        for paragraph in generated_document.paragraphs
    ]

    assert "Empty Content Test" in paragraphs
    assert "Empty Section" in paragraphs


def test_generate_docx_preserves_unicode_text():
    """Verify DOCX generation preserves Bengali and special characters."""

    document = Document(
        title="বাংলা Document",
        document_type="report",
    )

    document.sections = [
        DocumentSection(
            section_key="unicode",
            heading="প্রকল্পের বিবরণ",
            content="বাংলাদেশের প্রযুক্তি উন্নয়ন — AI & Python.",
            position=1,
        ),
    ]

    output = generate_docx(document)
    generated_document = WordDocument(output)

    paragraphs = [
        paragraph.text
        for paragraph in generated_document.paragraphs
    ]

    assert "বাংলা Document" in paragraphs
    assert "প্রকল্পের বিবরণ" in paragraphs
    assert "বাংলাদেশের প্রযুক্তি উন্নয়ন — AI & Python." in paragraphs



def test_generate_docx_returns_valid_nonempty_file():
    """Verify generated output is a valid, non-empty DOCX file."""

    document = Document(
        title="Validation Test",
        document_type="report",
    )

    document.sections = []

    output = generate_docx(document)

    assert isinstance(output, BytesIO)
    assert output.getvalue()
    assert output.getvalue().startswith(b"PK")

    output.seek(0)
    generated_document = WordDocument(output)

    assert generated_document.core_properties.title == "Validation Test"


def test_generate_docx_includes_professional_header():
    """Verify generated DOCX includes the branded header."""

    document = Document(
        title="Header Test",
        document_type="report",
    )

    output = generate_docx(document)
    generated_document = WordDocument(output)

    header_text = " ".join(
        paragraph.text
        for paragraph in generated_document.sections[0].header.paragraphs
    )

    assert "DOCUFLOW AI" in header_text
    assert "DOCUMENT EXPORT" in header_text


def test_generate_docx_includes_automatic_page_number():
    """Verify the footer contains an automatic PAGE field."""

    document = Document(
        title="Footer Test",
        document_type="report",
    )

    output = generate_docx(document)
    generated_document = WordDocument(output)

    footer_xml = generated_document.sections[0].footer._element.xml

    assert 'w:instr="PAGE"' in footer_xml





