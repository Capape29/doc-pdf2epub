import { copyFileSync, mkdirSync, readdirSync } from "node:fs";
mkdirSync("public/ocr", { recursive: true });
function copy(path) {
  copyFileSync("node_modules/" + path, "public/ocr/" + path.split("/").pop());
}
copy("tesseract.js/dist/worker.min.js");
for (const name of readdirSync("node_modules/tesseract.js-core"))
  if (name.endsWith("-lstm.wasm.js")) copy("tesseract.js-core/" + name);
for (const lang of ["spa", "eng"])
  copy(
    "@tesseract.js-data/" +
      lang +
      "/4.0.0_best_int/" +
      lang +
      ".traineddata.gz",
  );
