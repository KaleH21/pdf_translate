import re
import unicodedata
from collections import Counter
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass

from docutranslate.translation.segmentation import split_source
from docutranslate.translation.terminology import Term, term_output, term_pattern

_NUMBER = r"[-+−]?(?:\d+(?:[.,]\d+)*|[.]\d+)(?:[eE][-+−]?\d+)?"
_UNIT = (
    r"(?:mg/dL|mmol/L|mmHg|kPa|MPa|kWh|kHz|MHz|GHz|Hz|mV|kV|[µμ]V|mA|[µμ]A|"
    r"MW|kW|mW|Wh|mm|cm|km|[µμ]m|nm|kg|mg|[µμ]g|ms|[µμ]s|ns|mL|mol|"
    r"°C|°F|dB|KiB|MiB|GiB|KB|MB|GB|Pa|W|V|A|m|s|g|K|Ω|%|L|N|J|F)"
)
_TECHNICAL = (
    r"(?P<literal>\x60{1,3}[^\x60\n]+\x60{1,3}|\$\$[^$\n]+\$\$|\$[^$\n]+\$|"
    r"\\\([^\n]+?\\\)|\\\[[^\n]+?\\\]|"
    r"(?:https?://|www\.)[^\s<>\x60\"“”]*[^\s<>\x60\"“”.!,;:?)\]]|"
    r"(?<![\w.+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?!\w)|"
    r"\[\d+(?:\s*[,–-]\s*\d+)*\]|\([A-Z][a-z-]+(?: et al\.)?,\s*(?:19|20)\d{2}[a-z]?\)|"
    r"(?<!\w)(?:[A-Z][a-z]?[0-9₀-₉]+(?:[A-Z][a-z]?[0-9₀-₉]*)+|NaCl|CO₂|H₂O|"
    r"[A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_]+|[a-z][a-z0-9]+(?:[A-Z][a-z0-9]+)+|"
    r"[A-Z]{2,}-\d+[A-Z0-9-]*|[A-Z]{1,3}\d+[A-Z]?|v\d+(?:\.\d+)+)(?!\w)|"
    r"(?<![\w.])"
    rf"{_NUMBER}(?:[ \u00a0]*(?:×|±|–)[ \u00a0]*{_NUMBER})?"
    rf"(?:[ \u00a0]*{_UNIT}(?:[²³]|\^-?\d+)?(?:[/·]{_UNIT}(?:[²³]|\^-?\d+)?)*)?(?!\w))"
)
_MARKER = re.compile(r"(?<!\w)XQ[1-9]\d*(?!\w)")
_ABBREVIATION = re.compile(
    r"(?:\b(?:e\.g|i\.e|et al|Fig|Eq|Ref|Dr|Mr|Ms|vs|No)|\b[A-Z])\.$"
)


@dataclass(frozen=True)
class Span:
    start: int
    end: int
    original: str
    replacement: str
    technical: bool


def spans(text: str, terms: Sequence[Term] = ()) -> Iterator[Span]:
    alternatives = [
        f"(?P<t{i}>(?i:{term_pattern(term.source)}))" for i, term in enumerate(terms)
    ]
    pattern = "|".join([f"(?P<reserved>{_MARKER.pattern})", _TECHNICAL, *alternatives])
    for match in re.finditer(pattern, text):
        value = match[0]
        name = match.lastgroup or "literal"
        technical = not name.startswith("t")
        replacement = value if technical else term_output(terms[int(name[1:])], value)
        yield Span(match.start(), match.end(), value, replacement, technical)


def protect(text: str, terms: Sequence[Term] = ()) -> tuple[str, dict[str, str]]:
    pieces, literals, current = _mask(text, terms)
    pieces.append(text[current:])
    return unicodedata.normalize("NFC", "".join(pieces)), {
        key: span.replacement for key, span in literals.items()
    }


def _mask(text: str, terms: Sequence[Term]) -> tuple[list[str], dict[str, Span], int]:
    pieces: list[str] = []
    literals: dict[str, Span] = {}
    reserved = set(_MARKER.findall(text))
    index = current = 0
    for item in spans(text, terms):
        index += 1
        while f"XQ{index}" in reserved:
            index += 1
        key = f"XQ{index}"
        pieces.extend((text[current : item.start], key))
        literals[key] = item
        current = item.end
    return pieces, literals, current


def restore(text: str, literals: dict[str, str]) -> str | None:
    markers = _MARKER.findall(text)
    if len(markers) != len(literals) or set(markers) != literals.keys():
        return None
    return _MARKER.sub(lambda match: literals[match[0]], text)


def missing_technical(source: str, target: str) -> bool:
    required = Counter(span.original for span in spans(source))
    present = Counter(span.original for span in spans(target))
    return bool(required - present)


def split_prose(
    text: str,
    token_count: Callable[[str], int],
    max_tokens: int,
    terms: Sequence[Term] = (),
) -> Iterator[str]:
    # Retain exact source text on reconstruction, including terminology selections.
    pieces, literals, current = _mask(text, terms)
    masked = "".join([*pieces, text[current:]])
    markers = list(_MARKER.finditer(masked)) if literals else []
    bounds = [0]
    for match in re.finditer(r"[.!?]\s+(?=[A-ZÀ-Ỹ])", masked):
        if not _ABBREVIATION.search(
            masked[max(0, match.start() - 12) : match.start() + 1]
        ):
            bounds.append(match.end())
    bounds.append(len(masked))
    for start, stop in zip(bounds[:-1], bounds[1:], strict=True):
        while start < stop:
            span = next(split_source(masked[start:stop], token_count, max_tokens))
            end = start + span.end
            for match in markers:
                if match.start() >= end:
                    break
                if match.start() < end < match.end():
                    end = match.start() if match.start() > start else match.end()
                    break
            chunk = _MARKER.sub(
                lambda match: (
                    literals[match[0]].original if match[0] in literals else match[0]
                ),
                masked[start:end],
            )
            if chunk.strip():
                yield chunk
            start = end
