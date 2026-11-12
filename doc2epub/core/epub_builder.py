"""Generación de EPUB con XHTML seguro, capítulos y navegación."""

from io import BytesIO
import html
from pathlib import PurePosixPath
import uuid

from bs4 import BeautifulSoup, Tag
from ebooklib import epub

from doc2epub.core.models import BuildError, Document, Metadata
from doc2epub.core.validation import validate_epub

CSS = """body { line-height: 1.5; margin: 5%; }
p { margin: 0 0 .8em; } h1, h2, h3 { line-height: 1.2; }
img { max-width: 100%; height: auto; } table { max-width: 100%; border-collapse: collapse; }
td, th { border: 1px solid; padding: .3em; } pre { white-space: pre-wrap; }
.verse { margin: .5em 0; } .speech { margin: 1em 0; }
.speaker { margin: 0 0 .25em; font-weight: bold; break-after: avoid; page-break-after: avoid; }
.stage-direction { margin: .25em 0 .5em; font-style: italic; }
"""
ALLOWED = set("p h1 h2 h3 h4 h5 h6 ul ol li table thead tbody tfoot tr td th caption strong em b i u s blockquote pre code br hr img a sup sub div span dl dt dd figure figcaption".split())


def _clean(document: Document) -> BeautifulSoup:
    """Conserva estructura semántica y recursos locales autorizados."""
    soup = BeautifulSoup(document.html, "html.parser")
    names = {resource.name for resource in document.resources}
    for node in list(soup.find_all(True)):
        if node.name is None:
            continue
        if node.name in {"script", "style", "iframe", "object", "embed", "svg", "form"}:
            node.decompose()
        elif node.name not in ALLOWED:
            node.unwrap()
        else:
            attrs = dict(node.attrs)
            node.attrs = {}
            classes = [value for value in attrs.get("class", []) if value in {"verse", "speaker", "speech", "stage-direction"}]
            if classes:
                node["class"] = classes
            if node.name == "img":
                if attrs.get("src") not in names:
                    node.decompose()
                    continue
                node["src"] = attrs["src"]
                node["alt"] = str(attrs.get("alt", "Ilustración"))
            if node.name in {"td", "th"}:
                for attr in ("colspan", "rowspan"):
                    value = str(attrs.get(attr, ""))
                    if value.isdigit() and 0 < int(value) <= 100:
                        node[attr] = value
    # Elimina controles prohibidos por XML 1.0.
    clean = "".join(c for c in str(soup) if c in "\t\n\r" or 32 <= ord(c) <= 0xD7FF or 0xE000 <= ord(c) <= 0xFFFD or 0x10000 <= ord(c) <= 0x10FFFF)
    return BeautifulSoup(clean, "html.parser")


def _chapters(soup: BeautifulSoup, title: str) -> list[tuple[str, str]]:
    """Divide por títulos y limita el tamaño de XHTML para lectores móviles."""
    heading = "h1" if soup.find("h1") else "h2"
    groups: list[tuple[str, str]] = []
    parts: list[str] = []
    size = 0
    current = title
    limit = 48_000
    for node in soup.contents:
        if isinstance(node, Tag) and node.name == heading:
            if parts and any(part.strip() for part in parts):
                groups.append((current, "".join(parts)))
            parts, size = [], 0
            current = node.get_text(" ", strip=True) or title
        fragment = node.decode(formatter="minimal") if isinstance(node, Tag) else str(node)
        length = len(fragment.encode("utf-8"))
        if size + length > limit and parts:
            groups.append((current, "".join(parts)))
            current = current.removesuffix(" (continuación)") + " (continuación)"
            parts, size = [], 0
        # Una sola etiqueta enorme también debe poder dividirse sin truncarla.
        if length > limit and isinstance(node, Tag) and node.name == "p" and not node.find(True) and not node.get("class"):
            words = node.get_text().split()
            subparts: list[str] = []
            subtotal = 0
            for word in words:
                escaped = html.escape(word, quote=False)
                if subtotal + len(escaped.encode("utf-8")) > limit - 100 and subparts:
                    groups.append((current, "<p>" + " ".join(subparts) + "</p>"))
                    current = current.removesuffix(" (continuación)") + " (continuación)"
                    subparts, subtotal = [], 0
                subparts.append(escaped)
                subtotal += len(escaped.encode("utf-8")) + 1
            fragment = "<p>" + " ".join(subparts) + "</p>"
            length = len(fragment.encode("utf-8"))
        parts.append(fragment)
        size += length
    if parts and any(part.strip() for part in parts):
        groups.append((current, "".join(parts)))
    return groups


def build_epub(document: Document, metadata: Metadata) -> bytes:
    """Construye un EPUB 3 completamente en memoria."""
    if not metadata.title.strip() or not metadata.language.strip():
        raise BuildError("El título y el idioma no pueden estar vacíos.")
    try:
        book = epub.EpubBook()
        book.set_identifier(str(uuid.uuid4()))
        book.set_title(metadata.title)
        book.set_language(metadata.language)
        book.add_author(metadata.author or "Autor desconocido")
        seen: set[str] = set()
        for resource in document.resources:
            path = PurePosixPath(resource.name)
            if path.is_absolute() or ".." in path.parts or "\\" in resource.name or ":" in resource.name or not resource.name.startswith("images/") or resource.name in seen:
                raise BuildError("Ruta de recurso inválida o duplicada.")
            seen.add(resource.name)
            if resource.name == document.cover_name:
                book.set_cover(resource.name, resource.data)
                # EbookLib marca la portada como no lineal por defecto. Si no
                # existe un enlace a ella, EPUBCheck la considera inaccesible.
                book.get_item_with_id("cover").is_linear = True
            else:
                book.add_item(epub.EpubItem(file_name=resource.name, media_type=resource.media_type, content=resource.data))
        if document.cover_name is not None and document.cover_name not in seen:
            raise BuildError("La imagen de portada no está incluida en los recursos.")
        style = epub.EpubItem(uid="style", file_name="style.css", media_type="text/css", content=CSS.encode())
        book.add_item(style)
        soup = _clean(document)
        groups = _chapters(soup, metadata.title)
        if not groups:
            raise BuildError("No hay contenido válido para el EPUB.")
        chapters = []
        for index, (title, content) in enumerate(groups, 1):
            chapter = epub.EpubHtml(title=title, file_name=f"chapter-{index}.xhtml", lang=metadata.language)
            chapter.content = content
            chapter.add_item(style)
            book.add_item(chapter)
            chapters.append(chapter)
        book.toc = tuple(chapters)
        book.spine = (["cover"] if document.cover_name else []) + ["nav", *chapters]
        book.add_item(epub.EpubNcx())
        book.add_item(epub.EpubNav())
        output = BytesIO()
        epub.write_epub(output, book, {})
        result_bytes = output.getvalue()
        validate_epub(result_bytes)
        return result_bytes
    except BuildError:
        raise
    except Exception as exc:
        raise BuildError(f"No se pudo generar el EPUB: {exc}") from exc
