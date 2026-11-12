"""Extracción semántica de DOCX y reconstrucción aproximada de PDF."""

import html
from io import BytesIO
from pathlib import Path
from statistics import median
from typing import Any

import pymupdf as fitz
import mammoth
from bs4 import BeautifulSoup

from doc2epub.core import ocr
from doc2epub.core.models import Document, ExtractionError, Progress, Resource
from doc2epub.core.ocr_layout import normalize_speaker_labels


def _join_pages(chunks: list[str]) -> str:
    """Reconecta prosa entre páginas sin concatenar versos ni encabezados."""
    output = BeautifulSoup("", "html.parser")
    for chunk in chunks:
        page = BeautifulSoup(chunk, "html.parser")
        previous = output.find_all(recursive=False)
        following = page.find_all(recursive=False)
        if previous and "speech" in previous[-1].get("class", []):
            # La intervención puede continuar al empezar la siguiente página.
            # Solo incorpora versos/acotaciones antes del siguiente personaje.
            for node in list(following):
                if node.name != "p" or not set(node.get("class", [])).intersection({"verse", "stage-direction"}):
                    break
                previous[-1].append(node.extract())
            following = page.find_all(recursive=False)
        if previous and following:
            last, first = previous[-1], following[0]
            before, after = last.get_text(), first.get_text()
            if last.name == first.name == "p" and not last.get("class") and not first.get("class") and not last.find(True) and not first.find(True) and after[:1].islower() and before and before[-1] not in ".!?…:":
                last.string = (before[:-1] + after) if before.endswith("-") else before + " " + after
                first.decompose()
        for node in list(page.contents):
            output.append(node.extract())
    return str(output)


def _docx(data: bytes) -> Document:
    resources: list[Resource] = []
    warnings: list[str] = []

    def image_handler(image: Any) -> dict[str, str]:
        media = image.content_type
        if media not in {"image/png", "image/jpeg", "image/gif"}:
            warnings.append(f"Se omitió una imagen DOCX de tipo no compatible: {media}.")
            return {"alt": "Imagen no compatible"}
        extension = {"image/png": "png", "image/jpeg": "jpg", "image/gif": "gif"}[media]
        name = f"images/docx-{len(resources) + 1}.{extension}"
        with image.open() as stream:
            resources.append(Resource(name, media, stream.read()))
        return {"src": name}

    try:
        result = mammoth.convert_to_html(BytesIO(data), convert_image=mammoth.images.img_element(image_handler))
        return Document(result.value, resources, warnings + [message.message for message in result.messages])
    except Exception as exc:
        raise ExtractionError("El DOCX está corrupto o no se puede leer.") from exc


def _ordered_blocks(blocks: list[dict[str, Any]], width: float) -> list[dict[str, Any]]:
    """Ordena dos columnas solo cuando hay separación clara, respetando bloques anchos."""
    middle = width / 2
    left = [b for b in blocks if b["bbox"][2] < middle]
    right = [b for b in blocks if b["bbox"][0] > middle]
    if len(left) < 2 or len(right) < 2:
        return sorted(blocks, key=lambda b: (b["bbox"][1], b["bbox"][0]))
    wide = sorted([b for b in blocks if b not in left and b not in right], key=lambda b: b["bbox"][1])
    ordered = []
    remaining = left + right
    for boundary in wide:
        above = [b for b in remaining if b["bbox"][1] < boundary["bbox"][1]]
        ordered.extend(sorted(above, key=lambda b: (b["bbox"][0] > middle, b["bbox"][1])))
        remaining = [b for b in remaining if b not in above]
        ordered.append(boundary)
    ordered.extend(sorted(remaining, key=lambda b: (b["bbox"][0] > middle, b["bbox"][1])))
    return ordered


def _pdf(data: bytes, force_ocr: bool, language: str, progress: Progress | None) -> Document:
    result = Document("", warnings=["La estructura del PDF se reconstruye de forma aproximada."])
    chunks: list[str] = []
    checked = False
    try:
        pdf = fitz.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise ExtractionError("El PDF está corrupto o no se puede leer.") from exc
    with pdf:
        if pdf.needs_pass:
            raise ExtractionError("El PDF está cifrado; proporcione una copia sin contraseña.")
        for index, page in enumerate(pdf):
            if progress:
                progress("Extrayendo páginas", index + 1, len(pdf))
            blocks = page.get_text("dict")["blocks"]
            texts = [b for b in blocks if b["type"] == 0]
            spans = [s for b in texts for line in b["lines"] for s in line["spans"]]
            count = sum(c.isalnum() for s in spans for c in s["text"])
            area = page.rect.get_area()
            dominant = any(
                fitz.Rect(b["bbox"]).get_area() >= area * .7
                for b in blocks if b["type"] == 1
            )
            needs_ocr = force_ocr or count < 40 or (dominant and count < 120)
            if needs_ocr:
                if not force_ocr and not spans and not any(b["type"] == 1 for b in blocks):
                    result.warnings.append(f"Página {index + 1} vacía; se omitió.")
                    continue
                if not checked:
                    ocr.check_dependencies(language)
                    checked = True
                original = ocr.scan_image(page) if count == 0 else None
                try:
                    if original is not None and ocr.illustrated_cover(original):
                        cover = BytesIO()
                        original.save(cover, format="JPEG", quality=90)
                        name = "images/cover.jpg" if index == 0 else f"images/illustration-{index + 1}.jpg"
                        result.resources.append(Resource(name, "image/jpeg", cover.getvalue()))
                        if index == 0:
                            result.cover_name = name
                        if index != 0 or len(pdf) == 1:
                            chunks.append(f'<figure><img src="{name}" alt="Página ilustrada"/></figure>')
                        continue
                    content = ocr.recognize_page(data, index + 1, language, image=original, warnings=result.warnings)
                    if original is not None and content.startswith("<h1>Índice</h1>"):
                        # Conserva el índice impreso y genera un TOC independiente.
                        illustrated = BytesIO()
                        original.save(illustrated, format="JPEG", quality=90)
                        name = f"images/contents-{index + 1}.jpg"
                        result.resources.append(Resource(name, "image/jpeg", illustrated.getvalue()))
                        content = f'<h1>Índice original</h1><figure><img src="{name}" alt="Índice de la edición impresa"/></figure>'
                finally:
                    if original is not None:
                        original.close()
                if not content:
                    result.warnings.append(f"Página {index + 1}: OCR sin texto reconocido.")
                chunks.append(content)
                continue
            base = median(s["size"] for s in spans if s["text"].strip()) if spans else 12
            for block in _ordered_blocks(blocks, page.rect.width):
                if block["type"] == 1:
                    if fitz.Rect(block["bbox"]).get_area() >= area * .7:
                        result.warnings.append(f"Página {index + 1}: se omitió una imagen de fondo dominante.")
                        continue
                    try:
                        pix = fitz.Pixmap(block["image"])
                        if pix.colorspace is None:
                            raise ValueError("Imagen sin espacio de color")
                        if pix.n > 4:
                            pix = fitz.Pixmap(fitz.csRGB, pix)
                        name = f"images/pdf-{len(result.resources) + 1}.png"
                        result.resources.append(Resource(name, "image/png", pix.tobytes("png")))
                        chunks.append(f'<p><img src="{name}" alt="Ilustración"/></p>')
                    except Exception:
                        result.warnings.append(f"Página {index + 1}: no se pudo recuperar una imagen.")
                    continue
                if block["type"] != 0:
                    continue
                block_spans = [s for line in block["lines"] for s in line["spans"]]
                text = " ".join("".join(s["text"] for s in line["spans"]).strip() for line in block["lines"])
                if not text.strip():
                    continue
                size = max(s["size"] for s in block_spans)
                tag = "h1" if size >= base * 1.5 and len(text) < 180 else "h2" if size >= base * 1.25 and len(text) < 180 else "p"
                chunks.append(f"<{tag}>{html.escape(text)}</{tag}>")
    result.html = normalize_speaker_labels(_join_pages(chunks))
    return result


def extract_document(
    data: bytes, filename: str, *, force_ocr: bool = False,
    ocr_language: str = "spa", progress: Progress | None = None,
) -> Document:
    """Extrae bytes de un DOCX o PDF, aplicando OCR automático por página."""
    suffix = Path(filename).suffix.lower()
    if suffix not in {".docx", ".pdf"}:
        raise ExtractionError("Formato no admitido; use .docx o .pdf.")
    if not data:
        raise ExtractionError("El archivo está vacío.")
    if progress:
        progress("Leyendo documento", 0, 1)
    try:
        document = _docx(data) if suffix == ".docx" else _pdf(data, force_ocr, ocr_language, progress)
    except ExtractionError:
        raise
    except ocr.OCRError:
        raise
    except Exception as exc:
        raise ExtractionError(f"No se pudo extraer el documento: {exc}") from exc
    if suffix == ".docx" and force_ocr:
        document.warnings.append("La opción de OCR no tiene efecto sobre DOCX.")
    soup = BeautifulSoup(document.html, "html.parser")
    if not soup.get_text(strip=True) and not soup.find("img"):
        raise ExtractionError("El documento no contiene texto ni imágenes recuperables.")
    return document
