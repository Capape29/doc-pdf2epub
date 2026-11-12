"""Conversión de documentos a libros electrónicos accesibles."""

from doc2epub.core.epub_builder import build_epub
from doc2epub.core.parsers import extract_document

__all__ = ["build_epub", "extract_document"]
