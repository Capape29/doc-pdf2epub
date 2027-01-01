import { chromium } from "playwright-core";
import { preview } from "vite";
import JSZip from "jszip";
import assert from "node:assert/strict";
const server = await preview({ preview: { host: "127.0.0.1" } });
const browser = await chromium.launch({ channel: "msedge" });
try {
  const page = await browser.newPage({ viewport: { width: 390, height: 830 } });
  page.on("request", (r) => {
    if (r.url().startsWith("https:")) assert.equal(r.method(), "GET");
  });
  page.on("pageerror", console.error);
  page.on("console", (m) => {
    if (m.type() === "error") console.log(m.text().slice(0, 300));
  });
  for (const file of process.argv.slice(2)) {
    await page.goto(process.env.TEST_URL || server.resolvedUrls.local[0]);
    await page.locator(".drop input").setInputFiles(file);
    const mixed = file.endsWith("mixed.pdf");
    let ocr = false;
    const track = (r) => {
      if (r.url().includes("/ocr/")) ocr = true;
    };
    page.on("request", track);
    if (mixed) await page.locator('[name="ranges"]').fill("1");
    await page.locator("form button:last-child").click();
    await page
      .locator("a[download], [role=alert]")
      .first()
      .waitFor({ timeout: 60000 });
    assert.equal(await page.locator("[role=alert]").count(), 0);
    const bytes = await page
      .locator("a[download]")
      .evaluate(async (a) =>
        Array.from(new Uint8Array(await (await fetch(a.href)).arrayBuffer())),
      );
    const zip = await JSZip.loadAsync(bytes);
    assert.equal(
      await zip.file("mimetype").async("string"),
      "application/epub+zip",
    );
    const html = await zip.file("text.xhtml").async("string");
    assert.match(html, /Folio/i);
    if (file.endsWith(".pdf")) {
      assert.match(html, /<p>Folio digital<\/p>/i);
      assert.match(
        html,
        /<p>La lectura mejora la comprensión de los textos y permite aprender nuevas palabras\.<\/p>/i,
      );
      assert.match(html, /<p>Otro texto independiente\.<\/p>/i);
    }
    page.off("request", track);
    if (file.endsWith("margins.pdf")) {
      assert.equal(html.match(/Revista de lectura/gi)?.length, 4, html);
      assert.doesNotMatch(html, /Ediciones del Sur/i);
    }
    if (file.endsWith("numbered.pdf")) {
      for (const n of [41, 42, 43, 44]) {
        assert.equal(html.split("<p>" + n + "</p>").length - 1, 1, html);
      }
      assert.equal(html.match(/2026 se publicaron 42 libros/g)?.length, 4);
    }
    if (mixed) {
      assert.equal(ocr, false);
      assert.equal(html.match(/<img /g)?.length, 2);
    }
    console.log(file, "OK");
  }
} finally {
  await browser.close();
  await server.close();
}
