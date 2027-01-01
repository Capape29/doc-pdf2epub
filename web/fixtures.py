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

with pymupdf.open() as numbered, pymupdf.open() as book:
    for number in range(41, 45):
        numbered.insert_pdf(pymupdf.open(folder / "test.pdf"))
        page = numbered[-1]
        page.insert_text((40, 400), "En 2026 se publicaron 42 libros.", fontsize=24)
        page.insert_text((260, 505), str(number), fontsize=24)
        page.insert_text((260, 810), str(number), fontsize=24)
        if number < 43:
            book.insert_pdf(numbered, from_page=number-41, to_page=number-41)
        else:
            book.new_page().insert_image(page.rect, stream=page.get_pixmap().tobytes())
    book.save(folder / "numbered.pdf")

with pymupdf.open(folder / "test.pdf") as base, pymupdf.open() as book:
    for i in range(4):
        with pymupdf.open() as source:
            source.insert_pdf(base)
            page = source[0]
            page.insert_text((150, 38), "Revista de lectura", fontsize=20)
            page.insert_text((150, 470), "Revista de lectura", fontsize=20)
            page.insert_text((150, 802), "Ediciones del Sur", fontsize=20)
            if i < 2:
                book.insert_pdf(source)
            else:
                book.new_page().insert_image(page.rect, stream=page.get_pixmap().tobytes())
    book.save(folder / "margins.pdf")
