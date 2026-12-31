import { imagePages, classify } from "./pages";
import JSZip from "jszip";
import type { Worker } from "tesseract.js";
import { paragraphs, pdfLines } from "./lines";
import { removePageNumbers, type TextPage } from "./numbering";
const xml = (s: string) =>
  s
    .replace(
      /[^\x09\x0a\x0d\x20-\ud7ff\ue000-\ufffd\u{10000}-\u{10ffff}]/gu,
      "",
    )
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
const ns = 'xmlns="http://www.w3.org/1999/xhtml"';
export async function convert(
  file: File,
  title: string,
  author: string,
  lang: string,
  cover: File | undefined,
  report: (s: string, n: number) => void,
  ranges = "",
) {
  const zip = new JSZip();
  zip.file("mimetype", "application/epub+zip", { compression: "STORE" });
  zip.file(
    "META-INF/container.xml",
    '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>',
  );
  let images = "",
    count = 0,
    body = "";
  function addImage(data: Blob | string, type: string, isCover = false) {
    const id = "img" + ++count,
      path = id + "." + type.split("/")[1];
    zip.file(path, data, { base64: typeof data === "string" });
    images +=
      '<item id="' +
      id +
      '" href="' +
      path +
      '" media-type="' +
      type +
      '" ' +
      (isCover ? 'properties="cover-image"' : "") +
      "/>";
    return (
      '<img src="' +
      path +
      '" alt="' +
      (isCover ? "Portada" : "Ilustración") +
      '"/>'
    );
  }
  if (cover) {
    if (!["image/jpeg", "image/png"].includes(cover.type))
      throw Error("Usa una portada JPG o PNG.");
    body += "<div>" + addImage(cover, cover.type, true) + "</div>";
  }
  const data = await file.arrayBuffer();
  if (/\.docx$/i.test(file.name)) {
    report("Leyendo el documento", 25);
    const mammoth = await import("mammoth");
    const result = await mammoth.convertToHtml({ arrayBuffer: data });
    const template = document.createElement("template");
    template.innerHTML = result.value;
    function clean(node: Node): string {
      if (node.nodeType === 3) return xml(node.textContent || "");
      const tag = node.nodeName.toLowerCase();
      if (node instanceof HTMLImageElement) {
        const match = node.src.match(
          /^data:(image\/(?:png|jpeg|gif));base64,([A-Za-z0-9+/=]+)$/,
        );
        return match ? addImage(match[2], match[1]) : xml(node.alt);
      }
      if (tag === "br") return "<br/>";
      const inner = Array.from(node.childNodes, clean).join("");
      return /^(h[1-6]|p|ol|ul|li|em|strong|table|thead|tbody|tr|td|th|sup|sub|blockquote)$/.test(
        tag,
      )
        ? "<" + tag + ">" + inner + "</" + tag + ">"
        : inner;
    }
    body += clean(template.content);
  } else {
    const pdf = await import("pdfjs-dist");
    pdf.GlobalWorkerOptions.workerSrc = (
      await import("pdfjs-dist/build/pdf.worker.min.mjs?url")
    ).default;
    const task = pdf.getDocument({ data, useWasm: false });
    const doc = await task.promise;
    let worker: Worker | undefined;
    try {
      const preserved = imagePages(ranges, doc.numPages);
      const pages: (TextPage & { image: string })[] = [];
      for (let i = 1; i <= doc.numPages; i++) {
        const progress = 5 + (85 * (i - 1)) / doc.numPages;
        report("Página " + i + " de " + doc.numPages, progress);
        const page = await doc.getPage(i);
        const positions: number[] = [];
        let image = "";
        const size = page.getViewport({ scale: 1 });
        let content = preserved.has(i)
          ? ""
          : pdfLines(
              (await page.getTextContent()).items.filter(
                (item) => "str" in item,
              ),
              (row) =>
                positions.push(
                  size.convertToViewportPoint(row.x, row.y + row.size / 2)[1] /
                    size.height,
                ),
            );
        if (!content) {
          const canvas = document.createElement("canvas");
          const viewport = page.getViewport({
            scale: Math.min(3, 2600 / Math.max(size.width, size.height)),
          });
          canvas.width = viewport.width;
          canvas.height = viewport.height;
          await page.render({ canvas, viewport }).promise;
          const kind = preserved.has(i) ? "image" : classify(canvas);
          if (kind === "text") {
            report("OCR · Página " + i + " de " + doc.numPages, progress);
            if (!worker) {
              const { createWorker } = await import("tesseract.js");
              const base = new URL("./ocr/", location.href).href;
              worker = await createWorker(lang, 1, {
                workerPath: base + "worker.min.js",
                corePath: base,
                langPath: base.slice(0, -1),
                workerBlobURL: false,
              });
            }
            const { data } = await worker.recognize(
              canvas,
              {},
              { text: true, blocks: true },
            );
            if (data.confidence >= 50) {
              const blocks = data.blocks
                ?.flatMap((block) =>
                  block.paragraphs.map((p) => {
                    for (const line of p.lines) {
                      if (line.text.trim())
                        positions.push(
                          (line.bbox.y0 + line.bbox.y1) / (2 * canvas.height),
                        );
                    }
                    return p.text.trim();
                  }),
                )
                .filter(Boolean);
              content = blocks?.length ? blocks.join("\n\n") : data.text.trim();
            }
          }
          if (!content && kind !== "blank")
            image =
              "<div>" +
              addImage(
                canvas.toDataURL("image/jpeg").split(",")[1],
                "image/jpeg",
              ) +
              "</div>";
          canvas.width = 0;
        }
        pages.push({ text: content, positions, image });
        page.cleanup();
      }
      removePageNumbers(pages).forEach((content, index) => {
        body +=
          pages[index].image +
          paragraphs(content)
            .map((l) => "<p>" + xml(l) + "</p>")
            .join("");
      });
    } finally {
      await worker?.terminate();
      await task.destroy();
    }
  }
  report("Creando el EPUB", 95);
  const language = lang === "spa" ? "es" : "en",
    name = xml(title),
    id = crypto.randomUUID();
  const page = (s: string) =>
    `<html ${ns} xml:lang="${language}"><head><title>${name}</title><style>img{max-width:100%;height:auto}p{margin:.3em 0}table{border-collapse:collapse}td,th{border:1px solid;padding:.2em}</style></head><body>${s}</body></html>`;
  zip.file("text.xhtml", page(body));
  zip.file(
    "nav.xhtml",
    page(
      `<nav xmlns:epub="http://www.idpf.org/2007/ops" epub:type="toc"><ol><li><a href="text.xhtml">${name}</a></li></ol></nav>`,
    ),
  );
  zip.file(
    "book.opf",
    `<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">urn:uuid:${id}</dc:identifier><dc:title>${name}</dc:title><dc:language>${language}</dc:language>${author ? "<dc:creator>" + xml(author) + "</dc:creator>" : ""}<meta property="dcterms:modified">${new Date().toISOString().slice(0, 19)}Z</meta></metadata><manifest><item id="nav" properties="nav" href="nav.xhtml" media-type="application/xhtml+xml"/><item id="text" href="text.xhtml" media-type="application/xhtml+xml"/>${images}</manifest><spine><itemref idref="text"/></spine></package>`,
  );
  return zip.generateAsync({
    type: "blob",
    mimeType: "application/epub+zip",
    compression: "DEFLATE",
  });
}
