"""Interfaz de línea de comandos para convertir documentos."""

import argparse
import os
from pathlib import Path
import sys
import tempfile

from doc2epub import build_epub, extract_document
from doc2epub.core.models import ConversionError, Metadata


def _write_atomic(path: Path, content: bytes, overwrite: bool) -> None:
    """Publica un archivo completo sin sobrescribir salvo autorización."""
    temporary: str | None = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".doc2epub-", delete=False) as stream:
            temporary = stream.name
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        if overwrite:
            os.replace(temporary, path)
        else:
            # El enlace publica de forma atómica y falla si el destino ya existe.
            os.link(temporary, path)
    finally:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)


def main(argv: list[str] | None = None) -> int:
    """Ejecuta la CLI y devuelve un código de salida convencional."""
    parser = argparse.ArgumentParser(description="Convierta DOCX o PDF a EPUB.")
    sub = parser.add_subparsers(dest="command", required=True)
    convert = sub.add_parser("convert", help="Convertir un documento")
    convert.add_argument("input_file", type=Path)
    convert.add_argument("-o", "--output", required=True, type=Path)
    convert.add_argument("--title")
    convert.add_argument("--author", default="Autor desconocido")
    convert.add_argument("--language", default="es")
    convert.add_argument("--ocr-language", default="spa")
    convert.add_argument("--use-ocr", action="store_true", help="Forzar OCR en todas las páginas PDF")
    convert.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    def progress(stage: str, current: int, total: int) -> None:
        print(f"{stage}: {current}/{total}", file=sys.stderr)

    try:
        if args.input_file.resolve() == args.output.resolve():
            raise ConversionError("La entrada y la salida deben ser diferentes.")
        if args.output.suffix.lower() != ".epub":
            raise ConversionError("La salida debe tener extensión .epub.")
        if args.output.exists() and not args.overwrite:
            raise ConversionError("La salida ya existe; use --overwrite para reemplazarla.")
        document = extract_document(args.input_file.read_bytes(), args.input_file.name, force_ocr=args.use_ocr, ocr_language=args.ocr_language, progress=progress)
        for warning in document.warnings:
            print(f"Aviso: {warning}", file=sys.stderr)
        progress("Generando EPUB", 0, 1)
        content = build_epub(document, Metadata(args.title or args.input_file.stem, args.author, args.language))
        _write_atomic(args.output, content, args.overwrite)
        print(f"EPUB creado: {args.output}", file=sys.stderr)
        return 0
    except (ConversionError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
