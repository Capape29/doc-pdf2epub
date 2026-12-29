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
node smoke.mjs build/test.docx build/test.pdf build/scan.pdf
```

Para verificar la versión publicada, define TEST_URL con la URL pública antes de ejecutar smoke.mjs. Usa únicamente documentos sintéticos de prueba. La prueba verifica la palabra Folio dentro de cada EPUB.

## Publicación

GitHub Pages sirve la raíz de gh-pages. Para actualizar, compila y copia solo el contenido de dist/ a un clon aparte de esa rama, conserva .nojekyll, revisa los cambios y publica un commit. Los cambios de main no se despliegan automáticamente. No se requiere ningún servicio de pago.

## Alcance

DOCX conserva estructura básica e imágenes PNG, JPEG y GIF. Los PDF se leen línea a línea, sin reconstruir columnas, tablas ni ilustraciones. Solo se activa OCR cuando la página carece de texto extraíble. Los documentos grandes pueden exceder la memoria disponible. Cancelar recarga la página. No se garantiza uso sin conexión.
