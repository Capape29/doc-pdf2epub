export class PageError extends Error {}
export function imagePages(input: string, total: number) {
  const pages = new Set<number>();
  if (!input.trim()) return pages;
  for (const part of input.split(",")) {
    const m = part.trim().match(/^(\d+)(?:\s*-\s*(\d+))?$/);
    const a = Number(m?.[1]),
      b = Number(m?.[2] ?? a);
    if (!(a >= 1 && a <= b && b <= total))
      throw new PageError(
        "Usa páginas del 1 al " + total + ", separadas por comas o guiones.",
      );
    for (let i = a; i <= b; i++) pages.add(i);
  }
  return pages;
}
// Look for repeated narrow strokes across consecutive rows.
export function classify(canvas: HTMLCanvasElement) {
  const { width, height } = canvas;
  const p = canvas.getContext("2d")!.getImageData(0, 0, width, height).data;
  let ink = 0,
    run = 0;
  for (let y = 0; y < height; y++) {
    let strokes = 0,
      dark = 0,
      length = 0;
    for (let x = 0; x < width; x++) {
      const i = 4 * (y * width + x),
        light = (p[i] + 2 * p[i + 1] + p[i + 2]) / 4;
      if (light < 245) ink++;
      if (light < 175) {
        dark++;
        length++;
      } else {
        if (length && length <= width / 40) strokes++;
        length = 0;
      }
    }
    run = strokes >= 6 && dark < width * 0.42 ? run + 1 : 0;
    if (run >= 3) return "text";
  }
  return ink ? "image" : "blank";
}
