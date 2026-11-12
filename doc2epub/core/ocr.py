"""Reconocimiento de páginas PDF con Tesseract y Poppler."""

import html
import re
import shutil
from statistics import median
from io import BytesIO
from tempfile import TemporaryDirectory
from typing import Any

import pymupdf
import pytesseract
from pdf2image import convert_from_bytes
from PIL import Image, ImageOps

from doc2epub.core.models import OCRError
from doc2epub.core.ocr_layout import read_lines, structured_html


def check_dependencies(language: str) -> None:
    """Comprueba ejecutables e idiomas antes de procesar páginas."""
    if not shutil.which("pdftoppm") or not shutil.which("pdfinfo"):
        raise OCRError("Poppler no está instalado o no está en PATH (pdfinfo y pdftoppm).")
    try:
        pytesseract.get_tesseract_version()
        available = set(pytesseract.get_languages(config=""))
    except Exception as exc:
        raise OCRError("Tesseract no está instalado o no está en PATH.") from exc
    requested = language.split("+")
    if not all(re.fullmatch(r"[A-Za-z0-9_-]+", item) for item in requested):
        raise OCRError("Idioma OCR inválido; use spa o spa+eng.")
    missing = set(requested) - available
    if missing:
        raise OCRError(f"Instale los idiomas de Tesseract: {', '.join(sorted(missing))}.")


def text_to_html(text: str) -> str:
    """Escapa texto OCR y conserva saltos dentro de cada párrafo."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n").replace("\x0c", "")
    return "\n".join(
        "<p>" + "<br/>".join(html.escape(line.strip()) for line in part.strip().splitlines()) + "</p>"
        for part in re.split(r"\n\s*\n", normalized.strip()) if part.strip()
    )


def scan_image(page: Any) -> Image.Image | None:
    """Recupera una imagen dominante sin reinterpretar su espacio de color PDF.

    Solo se usa en páginas sin texto, sin máscaras y sin rotación interna.
    Evita dañar JPEG monocromos declarados incorrectamente como RGB.
    """
    candidates = []
    for item in page.get_images(full=True):
        if item[1]:  # Una máscara requiere la composición del renderizador.
            continue
        for rect, transform in page.get_image_rects(item[0], transform=True):
            if rect.get_area() >= page.rect.get_area() * .7 and abs(transform.b) < .01 and abs(transform.c) < .01:
                candidates.append(item[0])
    if len(candidates) != 1:
        return None
    try:
        content = page.parent.extract_image(candidates[0])["image"]
        with Image.open(BytesIO(content)) as image:
            image.load()
            result = ImageOps.exif_transpose(image).convert("RGB")
        if page.rotation:
            result = result.rotate(-page.rotation, expand=True)
        return result
    except (OSError, ValueError, RuntimeError):
        return None


def illustrated_cover(image: Image.Image) -> bool:
    """Reconoce portadas de color para conservarlas sin transcribir sus logotipos."""
    sample = image.convert("RGB").resize((64, 64))
    colorful = sum(max(sample.getpixel((x, y))) - min(sample.getpixel((x, y))) > 20 for y in range(64) for x in range(64))
    return colorful > 64 * 64 * .25


def _restore_dropcap(data: dict[str, Any], image: Image.Image, language: str) -> None:
    """Recupera una capitular omitida únicamente si hay hueco y confianza alta."""
    lines = read_lines(data)
    if len(lines) < 6:
        return
    typical = median(line.height for line in lines)
    body = [line for line in lines if typical * .7 <= line.height <= typical * 1.3]
    if len(body) < 4:
        return
    first = body[0]
    word = first.text.split()[0]
    left = min(line.left for line in body)
    if not word.islower() or len(word) > 3 or first.left - left < typical * 2 or abs(body[1].left - first.left) > typical:
        return
    box = (left, max(0, round(first.top - typical * .4)), first.left - 5, min(image.height, round(first.top + typical * 3.5)))
    crop = ImageOps.expand(image.crop(box), border=15, fill=255)
    result = pytesseract.image_to_data(crop, lang=language, config="--psm 10 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZÁÉÍÓÚÜÑ", output_type=pytesseract.Output.DICT, timeout=30)
    letters = [(str(text).strip(), float(conf)) for text, conf in zip(result["text"], result["conf"]) if str(text).strip()]
    if len(letters) == 1 and re.fullmatch(r"[A-ZÁÉÍÓÚÜÑ]", letters[0][0]) and letters[0][1] >= 60:
        for index, text in enumerate(data["text"]):
            if text == word and abs(data["top"][index] - first.top) <= typical:
                data["text"][index] = letters[0][0] + word
                break


def _recognize(image: Image.Image, language: str, page_number: int, warnings: list[str] | None) -> str:
    """Prepara una imagen y conserva coordenadas y confianza del reconocimiento."""
    prepared = ImageOps.autocontrast(ImageOps.grayscale(image))
    scale = min(2.0, 1800 / prepared.width, 4000 / prepared.height)
    if scale > 1.05 or max(prepared.size) > 4000:
        if max(prepared.size) > 4000:
            scale = 4000 / max(prepared.size)
        prepared = prepared.resize((round(prepared.width * scale), round(prepared.height * scale)), Image.Resampling.LANCZOS)
    prepared = ImageOps.expand(prepared, border=20, fill=255)
    result = pytesseract.image_to_data(
        prepared, lang=language, config="--psm 3", output_type=pytesseract.Output.DICT, timeout=120,
    )
    _restore_dropcap(result, prepared, language)
    confidences = [float(conf) for text, conf in zip(result["text"], result["conf"]) if str(text).strip() and float(conf) >= 0]
    if confidences and warnings is not None and (sum(confidences) / len(confidences) < 75 or sum(c < 50 for c in confidences) > len(confidences) * .2):
        warnings.append(f"Página {page_number}: OCR de confianza baja; revise el texto reconocido.")
    return structured_html(result, prepared.width, prepared.height)


def recognize_page(
    data: bytes, page_number: int, language: str = "spa", *,
    image: Image.Image | None = None, warnings: list[str] | None = None,
) -> str:
    """Reconoce una imagen original o renderiza una página, numerada desde uno."""
    try:
        if image is not None:
            return _recognize(image, language, page_number, warnings)
        with TemporaryDirectory(prefix="doc2epub-ocr-") as folder:
            paths = convert_from_bytes(
                data, dpi=300, first_page=page_number, last_page=page_number,
                output_folder=folder, paths_only=True, fmt="png", thread_count=1,
                timeout=120, size=3200,
            )
            if not paths:
                raise OCRError(f"No se pudo renderizar la página {page_number}.")
            with Image.open(str(paths[0])) as rendered:
                return _recognize(rendered, language, page_number, warnings)
    except OCRError:
        raise
    except Exception as exc:
        raise OCRError(f"Falló el OCR en la página {page_number}: {exc}") from exc
