// Process one page at a time. Only a single line break can split a word.
export function joinBrokenWords(text: string): string {
  return text.normalize("NFC").replace(
    /(\p{Ll})(?:[-\u2010\u00ad])[ \t]*\r?\n[ \t]*(?=\p{Ll})/gu,
    "$1",
  );
}
