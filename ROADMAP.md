# Folio · 30 días de mejoras

[Probar Folio](https://capape29.github.io/doc-pdf2epub/) · [Cómo funciona](README.md)

La meta es trabajar en una mejora por día, empezando por la calidad de lectura. El orden y los plazos pueden cambiar según las pruebas y los comentarios de quienes usan Folio. Una casilla marcada indica que la mejora está disponible y verificada en la web pública.

**Punto de partida.** Folio ya convierte PDF y DOCX a EPUB en el navegador, reconoce texto en español e inglés y permite conservar páginas como imágenes. También une palabras cortadas por un guion dentro de una misma página.

## Semana 1 · Calidad del texto

- [ ] **Día 1.** Reconstruir párrafos sin unir bloques de texto independientes.
- [ ] **Día 2.** Quitar la numeración de página sin borrar cifras del texto.
- [ ] **Día 3.** Detectar y eliminar encabezados y pies repetidos.
- [ ] **Día 4.** Unir palabras cortadas por un guion entre dos páginas.
- [ ] **Día 5.** Limpiar espacios y caracteres introducidos por el OCR.
- [ ] **Día 6.** Mantener separadas las intervenciones de un diálogo.
- [ ] **Día 7.** Respetar versos, nombres de personajes y acotaciones en poesía y teatro.

## Semana 2 · Estructura del libro

- [ ] **Día 8.** Identificar capítulos y secciones.
- [ ] **Día 9.** Crear un índice navegable a partir de los capítulos detectados.
- [ ] **Día 10.** Ofrecer la primera página del PDF como portada cuando corresponda.
- [ ] **Día 11.** Sugerir título y autor a partir de los metadatos del documento.
- [ ] **Día 12.** Conservar las ilustraciones de los PDF junto al texto correspondiente.
- [ ] **Día 13.** Recuperar negritas y cursivas cuando el PDF incluya esa información.
- [ ] **Día 14.** Ajustar sangrías, márgenes y espaciado del EPUB en distintos tamaños de pantalla.

## Semana 3 · Revisión antes de descargar

- [ ] **Día 15.** Mostrar miniaturas de las páginas del PDF.
- [ ] **Día 16.** Permitir elegir por página entre aplicar OCR, conservar la imagen u omitirla.
- [ ] **Día 17.** Incorporar una vista previa del EPUB.
- [ ] **Día 18.** Permitir corregir el texto reconocido antes de generar el libro.
- [ ] **Día 19.** Comparar el original y el resultado lado a lado.
- [ ] **Día 20.** Añadir un modo oscuro.
- [ ] **Día 21.** Adaptar la vista previa y la edición a celulares y tabletas.

## Semana 4 · Rendimiento y estabilidad

- [ ] **Día 22.** Medir y reducir el uso de memoria en libros extensos.
- [ ] **Día 23.** Procesar el contenido por bloques para mantener la interfaz disponible.
- [ ] **Día 24.** Ajustar la resolución y el contraste de los escaneos antes del OCR.
- [ ] **Día 25.** Mostrar una estimación del tiempo restante.
- [ ] **Día 26.** Permitir pausar y reanudar la conversión.
- [ ] **Día 27.** Permitir continuar si falla una página e indicar cuál requiere revisión.
- [ ] **Día 28.** Hacer que Folio se pueda instalar y usar sin conexión tras descargar los recursos necesarios.

## Días 29 y 30 · Preparación de Folio 1.0

- [ ] **Día 29.** Validar los EPUB y probarlos en distintos lectores electrónicos.
- [ ] **Día 30.** Revisar los resultados, actualizar la documentación y publicar Folio 1.0 si supera las pruebas.

## Cómo se verifica cada mejora

1. Reproducir el problema con un documento de ejemplo y definir el resultado esperado.
2. Implementar el cambio y probarlo con documentos reales y casos de regresión.
3. Revisar el EPUB generado y actualizar la documentación cuando corresponda.
4. Si las pruebas pasan, publicar en GitHub Pages, verificar la web y marcar la tarea.

El objetivo es mantener Folio gratuito, sin registro, con una interfaz sencilla y con el procesamiento en el dispositivo. Las mejoras deben funcionar sin enviar documentos a servidores ni depender de servicios de pago.

## Cómo compartir un caso de prueba

Si encuentras un problema, [abre una incidencia](https://github.com/Capape29/doc-pdf2epub/issues) e indica el formato del archivo, el navegador, qué esperabas y qué ocurrió. Para ilustrarlo, basta con un ejemplo breve sin datos personales. Las incidencias son públicas.
