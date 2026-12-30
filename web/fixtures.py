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
    page.insert_text((40, 165), "La lectura mejora la compren-\nsión de los textos y permite\naprender nuevas palabras.", fontsize=26)
    page.insert_text((40, 320), "Otro texto independiente.", fontsize=26)
    pdf.save(folder / "test.pdf")
    scan.new_page().insert_image(page.rect, stream=page.get_pixmap().tobytes())
    scan.save(folder / "scan.pdf")
    scan.new_page()
    scan.new_page().draw_circle((200,200),100,fill=(0,0,1))
    scan.insert_pdf(pdf)
    scan.save(folder / "mixed.pdf")
