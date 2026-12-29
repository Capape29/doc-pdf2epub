# Guía técnica de la versión en Python

Convierte DOCX y PDF a EPUB 3 adaptable mediante CLI y Streamlit. Conserva encabezados, listas, tablas e imágenes de DOCX. Reconstruye texto e ilustraciones de PDF y reconoce páginas escaneadas con OCR automático.

## Instalación

Requiere Python 3.11 o superior. Desde la raíz:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

En Linux, activar con `source .venv/bin/activate`. Para instalar sin herramientas de desarrollo: `python -m pip install .`. `requirements.txt` declara las mismas dependencias de ejecución.

### Dependencias OCR

Solo se necesitan cuando una página requiere reconocimiento:

- Windows: instalar Tesseract (por ejemplo, distribución UB Mannheim) y Poppler para Windows. Añadir las carpetas de ejecutables a `PATH`: deben estar disponibles `tesseract`, `pdfinfo` y `pdftoppm`. Instalar `spa.traineddata` en la carpeta `tessdata` de Tesseract y verificar con `tesseract --list-langs`.
- Debian/Ubuntu: `sudo apt install tesseract-ocr tesseract-ocr-spa poppler-utils`. Para inglés, instalar también `tesseract-ocr-eng`.

El programa informa qué herramienta o idioma falta; no instala ejecutables del sistema.

## CLI

```powershell
doc2epub convert documento.docx -o libro.epub --title "Mi libro" --author "Autora"
doc2epub convert escaneado.pdf -o libro.epub --use-ocr --ocr-language spa+eng --language es
```

También puede usarse `python -m doc2epub.cli convert ...`. El título predeterminado es el nombre del archivo y el autor «Autor desconocido». Idioma del libro: `es`; idioma OCR: `spa`.

El OCR automático se activa por página con menos de 40 caracteres alfanuméricos, o si una imagen cubre al menos el 70 % de la página y hay menos de 120 caracteres. Se omiten páginas vacías. `--use-ocr` fuerza la ruta OCR en todas las páginas PDF; en DOCX genera un aviso. Las páginas dominadas por una ilustración de color se conservan como imagen para evitar transcribir logotipos y elementos decorativos.

Los mensajes se emiten a stderr. Códigos: 0 éxito, 1 error de conversión o E/S, 2 argumentos inválidos. La salida se publica atómicamente; `--overwrite` permite reemplazarla. Sin esa opción se necesita un sistema de archivos con enlaces duros para publicar sin sobrescritura.

## Interfaz local con Streamlit

```powershell
python -m streamlit run doc2epub/app.py
```

Cargar un documento, completar metadatos y pulsar **Convertir**. Se puede revisar el texto extraído antes de descargar el resultado como `application/epub+zip`. Entrada y EPUB permanecen en memoria de la sesión, sin cachés compartidas. Las imágenes renderizadas por OCR usan directorios temporales administrados que se eliminan también ante errores. No se conserva un historial de conversiones.

El límite de carga es configurable mediante `server.maxUploadSize` de Streamlit. La aplicación está preparada para uso local; un despliegue público requiere configurar autenticación, límites de recursos y aislamiento.

## Biblioteca

```python
from pathlib import Path
from doc2epub import extract_document, build_epub
from doc2epub.core.models import Metadata

source = Path("documento.docx")
document = extract_document(source.read_bytes(), source.name)
Path("libro.epub").write_bytes(build_epub(document, Metadata("Mi libro")))
print(document.warnings)
```

`extract_document` acepta `force_ocr`, `ocr_language` y un callback `progress(etapa, actual, total)`. `build_epub` recibe un `Document` y `Metadata` y devuelve bytes. Las excepciones públicas `ExtractionError`, `OCRError` y `BuildError` heredan de `ConversionError`.

## Arquitectura y límites

- `core/parsers.py`: Mammoth para DOCX y PyMuPDF para PDF, detección de OCR por página y recuperación de imágenes.
- `core/ocr.py`: recupera la imagen original dominante en escaneos sin texto, evitando errores de color de algunos PDFs comprimidos. Si no es seguro extraerla, usa pdf2image a 300 DPI con dimensión máxima de 3200 píxeles. Prepara contraste y resolución para Tesseract y avisa de confianza baja.
- `core/ocr_layout.py`: reconstruye párrafos con coordenadas OCR, une palabras cortadas por salto de línea, recupera capitulares cuando hay evidencia visual y conserva renglones de verso e interlocutores. Omite folios y encabezados pequeños en márgenes. Son heurísticas; conviene revisar el texto.
- En diálogos con personajes en el margen, intercala los nombres y versos por posición vertical para evitar leer primero todos los personajes como una columna. Agrupa cada intervención, distingue acotaciones en cursiva y conserva la continuidad entre páginas; no reordena columnas de prosa sin esa evidencia geométrica.
- `core/epub_builder.py`: limpieza semántica, XHTML, recursos locales, metadatos, CSS adaptable, capítulos y navegación con EbookLib.
- `cli.py` y `app.py`: interfaces del mismo motor; `core/models.py`: contratos y excepciones.
- `core/validation.py`: verifica integridad ZIP, XML, recursos, navegación y orden de lectura antes de entregar un EPUB. Esta validación interna no sustituye EPUBCheck.

La estructura de PDF se reconstruye aproximadamente. Columnas complejas, tablas, fórmulas y notas pueden requerir revisión. El OCR depende de la calidad del escaneo y no recupera tipografía. No se duplica la imagen completa de una página escaneada junto al texto reconocido. Se admiten imágenes DOCX PNG, JPEG y GIF. Los scripts, estilos originales, enlaces y recursos externos se eliminan para crear un libro autocontenido.

Los capítulos se dividen por `h1`, o por `h2` si no hay `h1`. Los textos largos se reparten en archivos XHTML de aproximadamente 48 KB para facilitar su lectura en dispositivos móviles. Para PDF nativo se infieren encabezados mediante tamaños de fuente; en OCR se reconocen títulos como capítulos y escenas. El contenido anterior al primer encabezado se conserva como introducción. Las portadas de color se incorporan a los metadatos; los índices impresos detectados se conservan como imagen, mientras el EPUB genera su propia navegación por capítulos.

## Verificación

```powershell
python -m pytest
python -m mypy doc2epub
python -m build
```

La suite genera documentos en memoria e inspecciona XHTML, recursos y metadatos del EPUB. Incluye OCR con dobles por página, errores, CLI y Streamlit. La integración OCR real se omite si faltan herramientas o el idioma español. El chequeo de tipos usa la versión de Python activa; probar Python 3.11 en una matriz de CI es recomendable antes de publicar en PyPI.
