"""Contratos compartidos por las interfaces y el motor."""

from dataclasses import dataclass, field
from typing import Callable

Progress = Callable[[str, int, int], None]


class ConversionError(Exception):
    """Error de conversión que se puede mostrar al usuario."""


class ExtractionError(ConversionError):
    """Documento ilegible, vacío o no admitido."""


class OCRError(ConversionError):
    """Fallo de reconocimiento o dependencia OCR ausente."""


class BuildError(ConversionError):
    """No fue posible construir el libro electrónico."""


@dataclass(frozen=True)
class Resource:
    """Imagen incluida en el libro con ruta relativa interna."""

    name: str
    media_type: str
    data: bytes


@dataclass
class Document:
    """Contenido HTML extraído y recursos asociados."""

    html: str
    resources: list[Resource] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    cover_name: str | None = None


@dataclass(frozen=True)
class Metadata:
    """Metadatos bibliográficos del EPUB."""

    title: str
    author: str = "Autor desconocido"
    language: str = "es"
