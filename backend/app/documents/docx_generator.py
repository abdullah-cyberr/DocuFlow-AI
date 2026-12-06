
from io import BytesIO

from docx import Document as WordDocument
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from app.models.document import Document as DocumentModel


def add_page_number(paragraph) -> None:
    """Insert an automatic Word page number field."""

    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

    run = paragraph.add_run("Page ")
    run.font.size = Pt(9)

    page_field = OxmlElement("w:fldSimple")
    page_field.set(qn("w:instr"), "PAGE")

    paragraph._p.append(page_field)


def configure_document_styles(word_document) -> None:
    """Configure consistent document typography and spacing."""

    styles = word_document.styles

    normal = styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor(45, 45, 45)
    normal.paragraph_format.space_after = Pt(8)
    normal.paragraph_format.line_spacing = 1.15

    title = styles["Title"]
    title.font.name = "Arial"
    title.font.size = Pt(24)
    title.font.bold = True
    title.font.color.rgb = RGBColor(55, 65, 81)

    heading = styles["Heading 1"]
    heading.font.name = "Arial"
    heading.font.size = Pt(16)
    heading.font.bold = True
    heading.font.color.rgb = RGBColor(55, 65, 81)
    heading.paragraph_format.space_before = Pt(16)
    heading.paragraph_format.space_after = Pt(8)
    heading.paragraph_format.keep_with_next = True


def configure_page_layout(word_document) -> None:
    """Configure page margins, header, and footer."""

    for section in word_document.sections:
        section.top_margin = Inches(0.9)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)

        section.header_distance = Inches(0.4)
        section.footer_distance = Inches(0.4)

        # Configure document header.
        header = section.header
        header_paragraph = header.paragraphs[0]
        header_paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT

        header_run = header_paragraph.add_run(
            "DOCUFLOW AI  |  DOCUMENT EXPORT"
        )
        header_run.font.name = "Arial"
        header_run.font.size = Pt(8)
        header_run.font.color.rgb = RGBColor(120, 120, 120)

        # Configure document footer.
        footer = section.footer
        footer_paragraph = footer.paragraphs[0]

        add_page_number(footer_paragraph)


def generate_docx(document: DocumentModel) -> BytesIO:
    """Generate a professionally formatted DOCX file in memory."""

    word_document = WordDocument()

    configure_document_styles(word_document)
    configure_page_layout(word_document)

    # Add document title.
    title = word_document.add_paragraph(style="Title")
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.add_run(document.title)

    # Add document metadata.
    metadata = word_document.add_paragraph()
    metadata.alignment = WD_ALIGN_PARAGRAPH.CENTER

    metadata_run = metadata.add_run(
        f"Document Type: {document.document_type}"
    )
    metadata_run.italic = True
    metadata_run.font.size = Pt(9)
    metadata_run.font.color.rgb = RGBColor(110, 110, 110)

    # Add optional description.
    if document.description:
        description = word_document.add_paragraph()
        description.paragraph_format.space_before = Pt(12)
        description.add_run(document.description)

    # Add document sections in their defined order.
    ordered_sections = sorted(
        document.sections,
        key=lambda item: item.position,
    )

    for document_section in ordered_sections:
        word_document.add_heading(
            document_section.heading,
            level=1,
        )

        content = document_section.content or ""

        for line in content.splitlines():
            word_document.add_paragraph(line)

    # Set document properties.
    properties = word_document.core_properties
    properties.title = document.title
    properties.subject = document.document_type
    properties.author = "DocuFlow AI"

    # Save the generated document in memory.
    output = BytesIO()
    word_document.save(output)
    output.seek(0)

    return output
