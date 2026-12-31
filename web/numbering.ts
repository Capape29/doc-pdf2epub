export type TextPage = { text: string; positions: number[] };

// Positions are fractions of the visible page height, measured from the top.
// Compare printed numbers with PDF indices so covers and missing pages are OK.
export function removePageNumbers(pages: TextPage[]) {
  const candidates = new Map<
    string,
    { page: number; line: number; y: number }[]
  >();
  const lines = pages.map((p) => p.text.split(/\r?\n/));
  lines.forEach((rows, page) => {
    const positions = pages[page].positions;
    const indices = rows.flatMap((s, i) => (s.trim() ? [i] : []));
    if (indices.length !== positions.length || indices.length < 2) return;
    indices.forEach((line, i) => {
      const y = positions[i];
      if (!(y >= 0 && y <= 1 && (y <= 0.1 || y >= 0.9))) return;
      const match = rows[line]
        .trim()
        // OCR may insert a bracket between the opening dash and the digits.
        .replace(/^([-–—])\](?=\d+[-–—]$)/u, "$1")
        .match(
          /^(?:(?:pág(?:ina)?\.?|page)\s+)?(?:[-–—]\s*)?(\d{1,4})(?:\s*[-–—])?$/iu,
        );
      if (!match) return;
      const number = Number(match[1]);
      if (!number || (number >= 1500 && number <= 2100)) return;
      const edge = y < 0.5 ? "top" : "bottom";
      // A row in a table or a nearby paragraph is not an isolated folio.
      if (positions.some((other, j) => j !== i && Math.abs(other - y) < 0.035))
        return;
      const key = edge + ":" + (number - page);
      const group = candidates.get(key) ?? [];
      group.push({ page, line, y });
      candidates.set(key, group);
    });
  });
  for (const group of candidates.values()) {
    group.forEach(({ page, line, y }, i) => {
      const confirmed = [group[i - 1], group[i + 1]].some(
        (other) =>
          other &&
          Math.abs(other.page - page) <= 3 &&
          Math.abs(other.y - y) <= 0.035,
      );
      if (confirmed) lines[page][line] = "";
    });
  }
  return lines.map((rows) => rows.join("\n"));
}
