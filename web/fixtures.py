"""Generate synthetic inputs for the browser smoke test."""
from pathlib import Path

import docx
import pymupdf

folder = Path(__file__).parent / "build"
folder.mkdir(exist_ok=True)
document = docx.Document()
document.add_heading("Folio digital")
document.save(folder / "test.docx")
with pymupdf.open() as pdf, pymupdf.open() as scan:
    page = pdf.new_page()
    page.insert_text((40, 100), "Folio digital", fontsize=36)
    pdf.save(folder / "test.pdf")
    scan.new_page().insert_image(page.rect, stream=page.get_pixmap().tobytes())
    scan.save(folder / "scan.pdf")
