import assert from "node:assert/strict";
import { joinBrokenWords, paragraphs, pdfLines } from "./lines.ts";
assert.deepEqual(paragraphs("* Presentación *\nque pierde el sentido"),
  ["* Presentación *", "que pierde el sentido"]);

assert.deepEqual(
  paragraphs(
    "Capítulo I\nEl hombre caminaba lentamente\npor las calles de aquella ciudad\nmientras miraba las casas.",
  ),
  [
    "Capítulo I",
    "El hombre caminaba lentamente por las calles de aquella ciudad mientras miraba las casas.",
  ],
);
assert.deepEqual(
  paragraphs("—Una pregunta\n—Dime\n• uno\n• dos\n1. tres\n2. cuatro"),
  ["—Una pregunta", "—Dime", "• uno", "• dos", "1. tres", "2. cuatro"],
);
assert.deepEqual(
  paragraphs("primer bloque\n\nsegundo bloque\ncon informa-\nción"),
  ["primer bloque", "segundo bloque con información"],
);
const row = (str, y, x = 20, height = 10) => ({
  str,
  transform: [1, 0, 0, 1, x, y],
  height,
});
assert.deepEqual(
  paragraphs(
    pdfLines([
      row("El viaje", 120, 20, 14),
      row("una historia", 104),
      row("de aventuras", 92),
      row("otra sección", 65),
      row("con sangría", 53, 35),
    ]),
  ),
  ["El viaje", "una historia de aventuras", "otra sección", "con sangría"],
);

for (const [input, output] of [
  ["Una pala-\nbra.", "Una palabra."],
  ["compren‐  \r\n  sión", "comprensión"],
  ["geo\u00ad\ngra-\nfía", "geografía"],
  ["teórico-práctico", "teórico-práctico"],
  ["—Hola —\ndijo", "—Hola —\ndijo"],
  ["fin-\nOtro", "fin-\nOtro"],
  ["fin-\n\notra", "fin-\n\notra"],
  ["2025-\n2026", "2025-\n2026"],
  ["uno -\ndos", "uno -\ndos"],
])
  assert.equal(joinBrokenWords(input), output);
