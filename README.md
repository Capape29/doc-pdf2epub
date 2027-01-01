# Folio · De PDF y DOCX a EPUB

Folio es una herramienta gratuita que convierte documentos PDF y DOCX en libros electrónicos **EPUB 3** desde el navegador. El texto se adapta al ancho de la pantalla y al tamaño de letra que elijas en tu lector. Así puedes leer en el móvil sin ampliar y desplazar cada página del PDF.

**[Abrir Folio](https://capape29.github.io/doc-pdf2epub/)** · Sin registro ni instalación

## Próximas mejoras

El próximo paso es unir palabras cortadas por un guion entre dos páginas.

[Consulta el plan de 30 días y sigue el progreso de Folio](ROADMAP.md).

## Cómo convertir un documento

1. Abre Folio y arrastra un PDF o DOCX al área de conversión. También puedes pulsar **Seleccionar archivo**.
2. Revisa el título y elige el idioma del libro, español o inglés. Ese idioma también se usará para reconocer el texto de los escaneos. Puedes añadir el autor y una portada en JPG o PNG.
3. Si tu PDF contiene páginas cuya composición quieras conservar, indica sus números en **Conservar como imagen, sin OCR**. Puedes dejar el campo vacío para que Folio decida automáticamente.
4. Pulsa **Convertir a EPUB** y mantén la pestaña abierta mientras avanza la conversión.
5. Pulsa **Descargar EPUB** y abre el archivo en tu aplicación de lectura.

> **Ejemplo.** Si la portada está en la primera página y hay mapas en las páginas 3 a 5, escribe `1, 3-5`. Cuenta desde la primera página del archivo, aunque la numeración impresa empiece después. Esas páginas conservarán su diseño como imágenes y su texto no cambiará de tamaño con la letra del lector.

## Qué conserva Folio

| Documento | Resultado en el EPUB |
| --- | --- |
| DOCX | Conserva títulos, listas, tablas, énfasis e imágenes compatibles en PNG, JPEG y GIF. |
| PDF con texto seleccionable | Agrupa líneas en párrafos según su posición, tamaño y contenido. Intenta unir palabras cortadas por un guion al final del renglón. |
| PDF escaneado | Busca indicios de texto en cada página sin texto extraíble y aplica reconocimiento óptico de caracteres (OCR) cuando corresponde. |
| PDF con páginas mixtas | Combina los métodos anteriores según el contenido de cada página. Omite las páginas en blanco que detecta y conserva como imágenes las que no puede transcribir con suficiente confianza. |

## Privacidad y rendimiento

**Tus documentos se procesan en tu dispositivo.** El navegador descarga la aplicación y, cuando hace falta, los componentes de OCR desde GitHub Pages. La conversión utiliza el procesador y la memoria de tu equipo. Folio no envía el documento ni el EPUB a un servidor.

Los libros escaneados pueden tardar varios minutos. Si el navegador se queda sin memoria, prueba a dividir el PDF en partes más pequeñas.

## Qué conviene revisar

- **Encabezados y pies.** Folio elimina líneas aisladas que se repiten en el mismo margen de páginas consecutivas o alternas. Un título repetido en esa posición podría desaparecer. Los encabezados que cambian mucho entre páginas pueden conservarse.

- **Numeración.** En PDF digitales y escaneados, Folio quita los números aislados del margen superior o inferior cuando forman una secuencia entre páginas cercanas. Puede conservar números sueltos o romanos. Las páginas guardadas como imagen permanecen intactas.

- **Párrafos.** Folio intenta reconstruirlos dentro de cada página, también en los escaneos. Puede interpretar versos como prosa o dejar un salto cuando una oración termina justo al final de una línea.

- **Diseños complejos.** En PDF, las columnas pueden leerse en un orden inesperado y algunas ilustraciones o tablas pueden perderse. Conserva esas páginas como imágenes si el diseño es importante.
- **Calidad del escaneo.** Las manchas, el texto inclinado y la baja resolución pueden provocar errores de reconocimiento.
- **Guiones.** Folio puede reconstruir «comprensión» cuando una línea termina en «compren-» y la siguiente empieza por «sión». Si un compuesto como «teórico-práctico» se divide justo por el guion, también podría perderlo.

## Tecnologías

| Función en la web | Tecnologías |
| --- | --- |
| Interfaz y compilación | React, TypeScript y Vite |
| Lectura de PDF y renderizado de páginas | PDF.js y Canvas API |
| Conversión de DOCX a HTML | Mammoth.js |
| Reconocimiento de texto en el navegador | Tesseract.js, WebAssembly y Web Workers |
| Creación del EPUB 3 | XHTML, metadatos OPF y empaquetado con JSZip |
| Alojamiento de la web estática | GitHub Pages |

El repositorio también incluye una **versión en Python** para automatizar conversiones desde la terminal o trabajar con una interfaz local en Streamlit. Utiliza PyMuPDF, Mammoth, Tesseract y EbookLib. Los dos motores aplican reglas de conversión distintas, por lo que sus resultados pueden variar.

## Documentación técnica

- [Desarrollo y pruebas de la aplicación web](web/README.md)
- [Versión en Python, línea de comandos y biblioteca](docs/python.md)
