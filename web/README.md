# Folio

[Web pública](https://capape29.github.io/doc-pdf2epub/). El navegador ejecuta la conversión. GitHub Pages sirve los recursos estáticos y recibe las solicitudes HTTP habituales, incluidos los recursos de OCR cuando hacen falta.

Con Node 24, desde web/:

```powershell
npm.cmd ci
npm.cmd run dev
```

Para compilar y probar con Edge y el entorno Python de desarrollo del proyecto:

```powershell
npm.cmd run build
..\.venv\Scripts\python.exe fixtures.py
node lines.test.mjs
node numbering.test.mjs
node smoke.mjs build/margins.pdf build/numbered.pdf build/mixed.pdf build/test.docx build/test.pdf build/scan.pdf
```

Para verificar la versión publicada, define TEST_URL con la URL pública antes de ejecutar smoke.mjs. Usa únicamente documentos sintéticos de prueba. La prueba verifica la palabra Folio dentro de cada EPUB.

## Publicación

GitHub Pages sirve la raíz de gh-pages. Para actualizar, compila y copia solo el contenido de dist/ a un clon aparte de esa rama, conserva .nojekyll, revisa los cambios y publica un commit. Los cambios de main no se despliegan automáticamente. No se requiere ningún servicio de pago.

## Alcance

Después de quitar la numeración, Folio compara la primera y la última línea visibles de páginas consecutivas o alternas. Busca líneas aisladas en el 8 % exterior de cada margen, o el 12 % para títulos entre adornos. Tolera cambios de mayúsculas, tildes y puntuación. La prueba margins.pdf comprueba que una frase repetida en el cuerpo se conserve aunque coincida con el encabezado.

El filtro de numeración compara las posiciones verticales de las líneas de PDF.js y Tesseract antes de reconstruir los párrafos. Busca números aislados en el 10 % superior o inferior. Exige que otra página a una distancia máxima de tres páginas confirme la secuencia y la posición. Conserva las cifras del rango 1500–2100 por si son años. La prueba numbered.pdf repite cada número en el cuerpo y el pie de páginas digitales y escaneadas.

DOCX conserva estructura básica e imágenes PNG, JPEG y GIF. En PDF se reconstruyen párrafos dentro de cada página según el espaciado, la sangría y los bloques del OCR, sin reconstruir columnas, tablas ni ilustraciones. El OCR busca trazos de texto en páginas sin texto extraíble. Si la confianza es inferior a 50 se conserva la imagen. Las páginas blancas se omiten. Usa 1, 3-5 para conservar esas páginas completas como imágenes sin OCR, contando desde 1. Los documentos grandes pueden exceder la memoria disponible. Cancelar recarga la página. No se garantiza uso sin conexión.


En PDF y OCR se unen fragmentos separados por un guion al final de línea entre minúsculas de la misma página. Un compuesto partido justo en su guion puede perderlo. Ejecuta node lines.test.mjs para comprobar estas reglas.
