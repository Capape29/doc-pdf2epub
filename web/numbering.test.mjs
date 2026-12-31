import assert from "node:assert/strict";
import { removePageNumbers } from "./numbering.ts";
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
