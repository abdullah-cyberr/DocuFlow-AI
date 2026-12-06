
import html
import subprocess
import tempfile
from io import BytesIO
from pathlib import Path
from shutil import which

import pymupdf

from app.core.config import get_settings
from app.models.document import Document as DocumentModel


BENGALI_FONT_PATH = (
    Path(__file__).resolve().parent
    / "fonts"
    / "NotoSansBengali-Regular.ttf"
)

DEFAULT_EDGE_PATHS = (
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
)


def resolve_edge_path() -> Path:
    """Resolve and validate the configured Microsoft Edge executable."""

    configured_path = get_settings().edge_browser_path

    if configured_path:
        edge_path = Path(configured_path)
        if edge_path.is_file():
            return edge_path

        raise FileNotFoundError(
            f"Configured Edge browser not found: {edge_path}"
        )

    discovered_path = which("msedge")

    if discovered_path:
        return Path(discovered_path)

    for candidate in DEFAULT_EDGE_PATHS:
        if candidate.is_file():
            return candidate

    raise FileNotFoundError(
        "Microsoft Edge was not found. Configure EDGE_BROWSER_PATH."
    )


def build_html(document: DocumentModel) -> str:
    """Build a safe, printable HTML document."""

    if not BENGALI_FONT_PATH.is_file():
        raise FileNotFoundError(
            f"Bengali font not found: {BENGALI_FONT_PATH}"
        )

    title = html.escape(document.title or "")
    document_type = html.escape(document.document_type or "")
    font_uri = BENGALI_FONT_PATH.as_uri()

    description_html = ""

    if document.description:
        description_html = (
            f'<p class="description">'
            f'{html.escape(document.description)}'
            f"</p>"
        )

    ordered_sections = sorted(
        document.sections,
        key=lambda item: item.position,
    )

    sections_html = []

    for section in ordered_sections:
        heading = html.escape(section.heading or "")
        content = section.content or ""

        paragraphs = []

        for line in content.splitlines():
            if line.strip():
                paragraphs.append(
                    f"<p>{html.escape(line)}</p>"
                )

        sections_html.append(
            f'<section class="document-section">'
            f"<h2>{heading}</h2>"
            f'{"".join(paragraphs)}'
            f"</section>"
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>{title}</title>
<style>
@font-face {{
    font-family: "NotoBengali";
    src: url("{font_uri}") format("truetype");
    font-weight: 100 900;
}}

@page {{
    size: A4;
    margin: 25mm 22mm 22mm 22mm;

    @top-right {{
        content: "DOCUFLOW AI  |  DOCUMENT EXPORT";
        font-family: Arial, sans-serif;
        font-size: 8pt;
        color: #787878;
    }}

    @bottom-center {{
        content: "Page " counter(page);
        font-family: Arial, sans-serif;
        font-size: 8pt;
        color: #787878;
    }}
}}

* {{
    box-sizing: border-box;
}}

body {{
    font-family: "NotoBengali", Arial, sans-serif;
    font-size: 10pt;
    line-height: 1.65;
    color: #2d2d2d;
    overflow-wrap: break-word;
}}

h1 {{
    text-align: center;
    font-size: 22pt;
    line-height: 1.4;
    color: #374151;
    margin: 0 0 12pt;
}}

.document-type {{
    text-align: center;
    color: #777777;
    font-size: 9pt;
    margin-bottom: 20pt;
}}

.description {{
    margin-bottom: 18pt;
}}

.document-section {{
    margin-bottom: 14pt;
}}

h2 {{
    font-size: 15pt;
    line-height: 1.5;
    color: #374151;
    margin: 12pt 0 5pt;
    break-after: avoid;
}}

p {{
    margin: 0 0 7pt;
    white-space: pre-wrap;
}}
</style>
</head>
<body>
    <h1>{title}</h1>
    <div class="document-type">
        Document Type: {document_type}
    </div>
    {description_html}
    {"".join(sections_html)}
</body>
</html>"""


def generate_pdf(document: DocumentModel) -> BytesIO:
    """Generate a professional Unicode PDF using Microsoft Edge."""

    edge_path = resolve_edge_path()
    html_content = build_html(document)

    with tempfile.TemporaryDirectory(
        prefix="docuflow_pdf_"
    ) as temporary_directory:

        temp_dir = Path(temporary_directory)
        html_path = temp_dir / "document.html"
        pdf_path = temp_dir / "document.pdf"
        profile_path = temp_dir / "edge_profile"

        html_path.write_text(
            html_content,
            encoding="utf-8",
        )

        command = [
            str(edge_path),
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--disable-extensions",
            "--no-pdf-header-footer",
            f"--user-data-dir={profile_path}",
            f"--print-to-pdf={pdf_path}",
            html_path.as_uri(),
        ]

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=90,
            check=False,
        )

        if not pdf_path.is_file():
            raise RuntimeError(
                "Edge PDF generation failed. "
                f"Exit code: {result.returncode}. "
                f"Details: {result.stderr[-1000:]}"
            )

        pdf_bytes = pdf_path.read_bytes()

        if not pdf_bytes.startswith(b"%PDF-"):
            raise RuntimeError(
                "Edge produced an invalid PDF file."
            )

        pdf_document = pymupdf.open(
            stream=pdf_bytes,
            filetype="pdf",
        )

        try:
            metadata = pdf_document.metadata or {}

            metadata.update(
                {
                    "title": document.title or "",
                    "author": "DocuFlow AI",
                    "subject": document.document_type or "",
                }
            )

            pdf_document.set_metadata(metadata)
            final_pdf = pdf_document.tobytes()
        finally:
            pdf_document.close()

    output = BytesIO(final_pdf)
    output.seek(0)

    return output
