export type TextPage = { text: string; positions: number[] };

// Use the original row indices even after the numbering pass blanks a line.
export function cleanMargins(pages: TextPage[]) {
  const output = removePageNumbers(pages).map((text) => text.split("\n"));
  type Hit = { page: number; line: number; y: number };
  const groups = new Map<string, Hit[]>();
  pages.forEach(({ text, positions }, page) => {
    const rows = text.split(/\r?\n/);
    const indices = rows.flatMap((s, i) => (s.trim() ? [i] : []));
    if (
      indices.length !== positions.length ||
      !positions.some((y) => y > 0.1 && y < 0.9)
    )
      return;
    const visible = positions.flatMap((_, i) =>
      output[page][indices[i]].trim() ? [i] : [],
    );
    if (!visible.length) return;
    for (const top of [true, false]) {
      const i = visible.reduce((best, j) =>
        (top ? positions[j] < positions[best] : positions[j] > positions[best])
          ? j
          : best,
      );
      const y = positions[i],
        line = indices[i];
      const label = rows[line].trim();
      const margin = /^[*✦◆].*[*✦◆]$/u.test(label) ? 0.12 : 0.08;
      if (y < 0 || y > 1 || (top ? y > margin : y < 1 - margin)) continue;
      if (label.length > 90 || !/\p{L}{3}/u.test(label)) continue;
      if (visible.some((j) => j !== i && Math.abs(positions[j] - y) < 0.032))
        continue;
      let key = label
        .toLowerCase()
        .normalize("NFD")
        .replace(/\p{M}/gu, "")
        .replace(/[^\p{L}\p{N}]+/gu, " ")
        .trim();
      if (
        !top &&
        /^(?:powered by |scanned (?:with|by) )(?:\w{1,3} )?camscanner$/.test(
          key,
        ) &&
        key.length < 35
      )
        key = "camscanner";
      const id = (top ? "top:" : "bottom:") + key;
      const hits = groups.get(id) ?? [];
      hits.push({ page, line, y });
      groups.set(id, hits);
    }
  });
  for (const hits of groups.values()) {
    hits.forEach(({ page, line, y }, i) => {
      if (
        hits
          .slice(Math.max(0, i - 2), i + 3)
          .some(
            (other) =>
              other.page !== page &&
              Math.abs(other.page - page) <= 2 &&
              Math.abs(other.y - y) <= 0.015,
          )
      )
        output[page][line] = "";
    });
  }
  return output.map((rows) => rows.join("\n"));
}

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
