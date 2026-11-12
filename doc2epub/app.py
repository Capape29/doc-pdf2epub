"""Aplicación Streamlit con conversiones privadas por sesión."""

from pathlib import Path
import hashlib

import streamlit as st
from bs4 import BeautifulSoup

from doc2epub import build_epub, extract_document
from doc2epub.core.models import ConversionError, Metadata


def main() -> None:
    """Presenta el formulario y la descarga del libro generado."""
    st.set_page_config(page_title="doc-pdf2epub", page_icon="📚")
    st.title("Convertir documentos a EPUB")
    st.write("Convierte DOCX y PDF en libros de texto adaptable. El OCR se activa automáticamente cuando hace falta.")
    uploaded = st.file_uploader("Documento", type=["pdf", "docx"])
    title = st.text_input("Título", value=Path(uploaded.name).stem if uploaded else "", key=f"title-{uploaded.name if uploaded else 'empty'}")
    author = st.text_input("Autor", value="Autor desconocido")
    language = st.text_input("Idioma del libro", value="es")
    ocr_language = st.text_input("Idiomas de OCR", value="spa", help="Por ejemplo: spa+eng")
    force = st.checkbox("Forzar OCR en todas las páginas del PDF")
    signature = (
        hashlib.sha256(uploaded.getvalue()).hexdigest(), uploaded.name,
        title, author, language, ocr_language, force,
    ) if uploaded else None
    if st.session_state.get("conversion_signature") != signature:
        st.session_state.pop("converted", None)
    st.session_state["conversion_signature"] = signature
    if st.button("Convertir", disabled=uploaded is None):
        st.session_state.pop("converted", None)
        if uploaded is not None:
            bar = st.progress(0, text="Preparando conversión")

            def progress(stage: str, current: int, total: int) -> None:
                bar.progress(min(current / max(total, 1), 1.0) * .85, text=stage)

            try:
                document = extract_document(uploaded.getvalue(), uploaded.name, force_ocr=force, ocr_language=ocr_language, progress=progress)
                content = build_epub(document, Metadata(title or Path(uploaded.name).stem, author, language))
                preview = BeautifulSoup(document.html, "html.parser").get_text("\n", strip=True)
                st.session_state["converted"] = (uploaded.name, content, document.warnings, preview)
                bar.progress(1.0, text="EPUB listo")
            except ConversionError as exc:
                bar.empty()
                st.error(str(exc))
    converted = st.session_state.get("converted")
    if converted and uploaded and converted[0] == uploaded.name:
        for warning in converted[2]:
            st.warning(warning)
        if len(converted) > 3:
            with st.expander("Revisar texto antes de descargar"):
                st.text_area("Texto extraído", value=converted[3], height=350, disabled=True)
        st.download_button("Descargar EPUB", data=converted[1], file_name=f"{Path(uploaded.name).stem}.epub", mime="application/epub+zip")


if __name__ == "__main__":
    main()
