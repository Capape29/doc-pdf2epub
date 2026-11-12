"""Reconstrucción de párrafos y versos a partir de coordenadas OCR."""

from dataclasses import dataclass
import html
import re
from statistics import median
from typing import Any

from bs4 import BeautifulSoup, Tag


@dataclass
class Line:
    """Línea reconocida con posición y agrupación de Tesseract."""

    text: str
    left: int
    top: int
    right: int
    height: int
    paragraph: tuple[int, int]
    speaker: bool = False


def read_lines(data: dict[str, Any]) -> list[Line]:
    """Agrupa palabras en líneas respetando el orden de lectura del motor."""
    groups: dict[tuple[int, int, int], list[int]] = {}
    for index, text in enumerate(data["text"]):
        if not str(text).strip():
            continue
        key = (data["block_num"][index], data["par_num"][index], data["line_num"][index])
        groups.setdefault(key, []).append(index)
    lines = []
    for (block, paragraph, _), indices in groups.items():
        left = min(data["left"][i] for i in indices)
        top = min(data["top"][i] for i in indices)
        right = max(data["left"][i] + data["width"][i] for i in indices)
        bottom = max(data["top"][i] + data["height"][i] for i in indices)
        text = " ".join(str(data["text"][i]).strip() for i in indices)
        lines.append(Line(text, left, top, right, bottom - top, (block, paragraph)))
    return lines


def _dialogue_order(lines: list[Line], width: int) -> tuple[list[Line], bool]:
    """Intercala nombres del margen con sus versos, sin reordenar prosa en columnas.

    Tesseract puede leer todos los nombres como una columna independiente.
    Exigimos un cuerpo de varias líneas y rótulos cortos claramente situados
    a su izquierda antes de abandonar el orden de bloques del reconocedor.
    """
    typical = median(line.height for line in lines)
    body = [line for line in lines if len(line.text) >= 18 and typical * .7 <= line.height <= typical * 1.3 and not _heading(line.text)]
    if len(body) < 4:
        return lines, False
    body_left = median(line.left for line in body)
    if sum(abs(line.left - body_left) <= typical * 1.2 for line in body) < len(body) * .65:
        return lines, False
    labels: list[Line] = []
    for line in lines:
        clean = re.sub(r"^[\W_]+|[\W_]+$", "", line.text)
        if (
            clean and clean[0].isupper() and 2 <= len(clean) <= 45
            and len(clean.split()) <= 4 and not _heading(clean)
            and not re.search(r"[()\[\],;:!?\d]", line.text)
            and line.left < body_left - typical * .8
            and line.right - line.left < width * .4
            and line.height <= typical * 1.3
        ):
            labels.append(line)
    if not labels:
        return lines, False
    for line in labels:
        line.speaker = True
    return sorted(lines, key=lambda line: (line.top, line.left)), True


def _heading(text: str) -> bool:
    """Identifica títulos habituales sin convertir cada personaje en capítulo."""
    text = text.strip(" ·•▪■*.-")
    return bool(re.fullmatch(
        r"(?:escena\s+[\wáéíóúñ]+|cap[íi]tulo\s+[\wáéíóúñ]+|"
        r"parte\s+[\wáéíóúñ]+|presentaci[oó]n|pr[oó]logo|ep[íi]logo|"
        r"introducci[oó]n|[íi]ndice|sainete|interlocutores|personajes)",
        text, re.IGNORECASE,
    ))


def _prose(lines: list[Line]) -> str:
    """Une líneas de prosa y palabras divididas al final del renglón."""
    result = lines[0].text
    for line in lines[1:]:
        if re.search(r"[a-záéíóúüñ]{3,}-$", result, re.IGNORECASE) and re.match(r"[a-záéíóúüñ]", line.text):
            result = result[:-1] + line.text
        else:
            result += " " + line.text
    return html.escape(result)


def normalize_speaker_labels(content: str) -> str:
    """Corrige letras duplicadas en rótulos solo contra un reparto explícito.

    No cambia versos ni adivina nombres: exige una única coincidencia en
    «Interlocutores» o «Personajes» y conserva los nombres ya presentes allí.
    """
    soup = BeautifulSoup(content, "html.parser")
    heading = next((node for node in soup.find_all(["h1", "h2"]) if node.get_text(strip=True).casefold() in {"interlocutores", "personajes"}), None)
    if heading is None:
        return content
    names: set[str] = set()
    for node in heading.next_siblings:
        if not isinstance(node, Tag):
            continue
        if node.name in {"h1", "h2"}:
            break
        for line in node.get_text("\n").splitlines():
            if "," not in line:
                continue
            name = line.split(",", 1)[0].strip().upper()
            if re.fullmatch(r"[A-ZÁÉÍÓÚÜÑ][A-ZÁÉÍÓÚÜÑ .'-]{4,40}", name):
                names.add(name)
    for label in soup.select(".speaker strong"):
        current = label.get_text(strip=True)
        if current in names:
            continue
        candidates = {
            current[:index] + current[index + 1:]
            for index in range(1, len(current))
            if current[index] == current[index - 1]
        } & names
        if len(candidates) == 1:
            label.string = candidates.pop()
    return str(soup)


def structured_html(data: dict[str, Any], width: int, height: int) -> str:
    """Distingue títulos, prosa, interlocutores y renglones de verso."""
    lines = read_lines(data)
    if not lines:
        return ""
    typical = median(line.height for line in lines)
    lines = [line for line in lines if not (
        (line.top > height * .88 and re.fullmatch(r"[\W_]*\d{1,4}[\W_]*", line.text))
        or (len(lines) > 8 and line.top < height * .15 and line.height < typical * .78)
        or re.search(r"(?:powered\s+by\s+)?camscanner", line.text, re.IGNORECASE)
    )]
    if not lines:
        return ""
    contents = any(re.fullmatch(r"[\W_]*[ÍIíi]ndice[\W_]*", line.text) for line in lines[:3]) or sum(bool(re.search(r"\bescena\s+\w+", line.text, re.IGNORECASE)) for line in lines) >= 4
    lines, dialogue = _dialogue_order(lines, width) if not contents else (lines, False)
    body_right = max(line.right for line in lines)
    body_lines = [line for line in lines if typical * .7 <= line.height <= typical * 1.3]
    speakers = [line for line in lines if line.text.strip(" ·•▪■*.-\"").isupper() and len(line.text) < 45 and not _heading(line.text)]
    verse_page = dialogue or (len(body_lines) >= 4 and (
        (median(line.left for line in body_lines) > width * .15 and median(line.right for line in body_lines) < width * .8)
        or (bool(speakers) and median(len(line.text) for line in body_lines) < 65)
    ))
    output: list[str] = ["<h1>Índice</h1>"] if contents else []
    pending: list[Line] = []
    speech_open = False

    def flush() -> None:
        if not pending:
            return
        # La prosa justificada llega al borde derecho; los versos son cortos
        # y tienen longitudes variables. No se concatenan sus renglones.
        verse = verse_page or (len(pending) >= 2 and median(line.right for line in pending) < body_right - width * .10)
        if verse:
            output.append('<p class="verse">' + "<br/>".join(html.escape(line.text) for line in pending) + "</p>")
        else:
            output.append("<p>" + _prose(pending) + "</p>")
        pending.clear()

    for line in lines:
        clean = re.sub(r"^[\W_]+|[\W_]+$", "", line.text)
        if not clean:
            continue
        if contents and re.fullmatch(r"[ÍIíi]ndice", clean):
            continue
        heading = (not contents and _heading(clean)) or (
            not contents and 4 <= len(clean) < 100 and clean.isupper() and not re.search(r"\d", clean)
            and line.height >= typical * 1.6 and len(clean.split()) <= 10
        )
        speaker = line.speaker or (not dialogue and not heading and clean.isupper() and 2 <= len(clean) < 45 and len(clean.split()) <= 5 and not re.search(r"\d", clean))
        if heading or speaker:
            flush()
            if speech_open:
                output.append("</div>")
                speech_open = False
            if heading:
                output.append(f"<h1>{html.escape(clean)}</h1>")
            else:
                output.append(f'<div class="speech"><p class="speaker"><strong>{html.escape(clean.upper())}</strong></p>')
                speech_open = True
            continue
        if dialogue and line.text.strip().startswith(("(", "[")) and line.text.strip().endswith((")", "]")):
            flush()
            output.append(f'<p class="stage-direction"><em>{html.escape(line.text)}</em></p>')
            continue
        if pending:
            gap = line.top - (pending[-1].top + pending[-1].height) > typical * 1.4
            paragraph_changed = pending[-1].paragraph != line.paragraph
            continues = line.text[:1].islower() or pending[-1].text.endswith("-")
            if gap or (paragraph_changed and not verse_page and not continues) or (verse_page and pending[-1].paragraph[0] != line.paragraph[0]):
                flush()
        pending.append(line)
    flush()
    if speech_open:
        output.append("</div>")
    return "\n".join(output)
