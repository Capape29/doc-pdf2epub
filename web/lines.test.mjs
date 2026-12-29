import assert from "node:assert/strict";
import { joinBrokenWords } from "./lines.ts";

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
]) assert.equal(joinBrokenWords(input), output);
