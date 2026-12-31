// Process one page at a time. Only a single line break can split a word.
export function joinBrokenWords(text: string): string {
  return text
    .normalize("NFC")
    .replace(/(\p{Ll})(?:[-\u2010\u00ad])[ \t]*\r?\n[ \t]*(?=\p{Ll})/gu, "$1");
}

type Row = { text: string; x: number; y: number; size: number };

// PDF coordinates increase upwards. Keep layout boundaries before dehyphenating.
export function pdfLines(
  items: Iterable<{ str: string; transform: number[]; height: number }>,
  onRow?: (row: Row) => void,
) {
  const rows: Row[] = [];
  for (const item of items) {
    const [, , , , x, y] = item.transform;
    const last = rows.at(-1);
    if (last && Math.abs(last.y - y) <= 3) {
      last.text += item.str;
    } else if (item.str.trim()) {
      rows.push({ text: item.str, x, y, size: item.height || 10 });
    }
  }
  return rows
    .map((row, i) => {
      onRow?.(row);
      const prev = rows[i - 1];
      if (!prev) return row.text.trim();
      const step = (prev.y - row.y) / prev.size;
      const indent = (row.x - prev.x) / prev.size;
      const boundary =
        step <= 0 ||
        step > 1.65 ||
        Math.abs(row.size / prev.size - 1) > 0.15 ||
        indent > 0.8 ||
        indent < -3;
      return (boundary ? "\n" : "") + row.text.trim();
    })
    .join("\n");
}

const marker = /^(?:[—–•▪●*]|-\s|\d+[.)]\s|\p{L}\)\s)/u;
const heading =
  /^(?:(?:capítulo|chapter|parte|part|escena|acto)\s+(?:\d+|[ivxlcdm]+)\b|[*✦◆]+\s*.+?\s*[*✦◆]+$)/iu;

export function paragraphs(text: string): string[] {
  const result: string[] = [];
  for (const block of text.split(/\r?\n[ \t]*\r?\n/)) {
    const lines = joinBrokenWords(block)
      .split(/\r?\n/)
      .map((s) => s.trim())
      .filter(Boolean);
    let previous = "";
    for (const line of lines) {
      const separate =
        !previous ||
        marker.test(line) ||
        heading.test(line) ||
        heading.test(previous) ||
        !/\p{Ll}/u.test(previous) ||
        /[.!?…:]["'»”)]*$/u.test(previous) ||
        (!/^\p{Ll}/u.test(line) &&
          !/[,;]$/.test(previous) &&
          previous.length < 45);
      if (separate) result.push(line);
      else result[result.length - 1] += " " + line;
      previous = line;
    }
  }
  return result;
}
