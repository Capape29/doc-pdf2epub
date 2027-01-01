import assert from "node:assert/strict";
import { cleanMargins, removePageNumbers } from "./numbering.ts";
const decorated = {
  text: "* Presentación *\ncontenido",
  positions: [0.109, 0.19],
};
assert.deepEqual(cleanMargins([decorated, decorated]), [
  "\ncontenido",
  "\ncontenido",
]);
const sheet = (title, y = 0.05) => ({
  text: title + "\nPresentación\n-11-\nPowered by EY CamScanner",
  positions: [y, 0.4, 0.9, 0.987],
});
const pair = [
  sheet("* Presentación *"),
  {
    text: "PRESENTACION\nPresentación\n-12-\nPowered by CamScanner",
    positions: [0.052, 0.4, 0.9, 0.987],
  },
];
assert.deepEqual(
  cleanMargins(pair).map((t) => t.trim()),
  ["Presentación", "Presentación"],
);
for (const pages of [
  [sheet("Título")],
  [sheet("Título"), sheet("Título", 0.18)],
  [sheet("Capítulo 1"), sheet("Capítulo 2")],
]) {
  assert.deepEqual(
    cleanMargins(pages).map((t) => t.split("\n")[0]),
    pages.map((p) => p.text.split("\n")[0]),
  );
}
const close = {
  text: "Título\ntexto\ncontenido",
  positions: [0.06, 0.08, 0.3],
};
assert.deepEqual(cleanMargins([close, close]), [close.text, close.text]);
assert.deepEqual(
  cleanMargins([topPage("Autor"), topPage("Obra"), topPage("Autor")]).map((s) =>
    s.trim(),
  ),
  ["texto", "Obra\ntexto", "texto"],
);
function topPage(label) {
  return { text: label + "\ntexto", positions: [0.05, 0.4] };
}
const scans = ["-]11-", "-12-"].map((n) => ({
  text: "Texto\n" + n + "\nMarca del escáner",
  positions: [0.83, 0.902, 0.987],
}));
assert.deepEqual(
  removePageNumbers(scans),
  Array(2).fill("Texto\n\nMarca del escáner"),
);

const bottom = (n, y = 0.95) => ({
  text: "En 2026, 42 libros.\n\n" + n,
  positions: [0.5, y],
});
const top = (n) => ({ text: n + "\nTexto", positions: [0.05, 0.25] });
const keep = (...pages) =>
  assert.deepEqual(
    removePageNumbers(pages),
    pages.map((p) => p.text),
  );
const image = { text: "", positions: [] };
assert.deepEqual(
  removePageNumbers([bottom("— 11 —"), image, bottom("13")]).map((s) =>
    s.trim(),
  ),
  ["En 2026, 42 libros.", "", "En 2026, 42 libros."],
);
assert.deepEqual(
  removePageNumbers([top("Pág. 5"), top("Página 6")]).map((s) => s.trim()),
  ["Texto", "Texto"],
);
keep(bottom("1"));
keep(bottom("1"), bottom("3"));
keep(bottom("1"), top("2"));
keep(bottom("2025"), bottom("2026"));
keep(bottom("12", 0.6), bottom("13", 0.6));
keep(bottom("42 libros"), bottom("43 libros"));
keep(bottom("1", 0.91), bottom("2", 0.99));
keep(...[1, 2].map((n) => ({ text: "Tabla\n" + n, positions: [0.92, 0.94] })));
keep(...[1, 2].map((n) => ({ text: "Total\n" + n, positions: [0.94] })));
