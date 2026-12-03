import re
from collections.abc import Callable, Iterator

from docutranslate.translation.segmentation import split_source

# Keep compound quantities and scientific notation intact before normalization.
_NUMBER = r"[-+−]?\d+(?:[.,]\d+)*(?:[eE][-+]?\d+)?"
_UNIT = (
    r"(?:GHz|MHz|kHz|Hz|kWh|mWh|Wh|kW|mW|MW|W|kV|mV|µV|μV|V|mA|µA|μA|A|"
    r"MPa|kPa|Pa|mm|cm|km|µm|μm|nm|m|kg|mg|µg|μg|g|ms|µs|μs|ns|s|"
    r"°C|°F|K|dB|KiB|MiB|GiB|KB|MB|GB|Ω|%)"
)
_TECHNICAL = re.compile(
    rf"\x60[^\x60\n]+\x60|\$[^$\n]+\$|\[\d+(?:\s*[,–-]\s*\d+)*\]"
    rf"|(?<![\w.]){_NUMBER}(?:[ \u00a0]*{_UNIT})?(?!\w)"
)
_MARKER = re.compile(r"(?<![\w])XQ[1-9]\d*(?!\w)")


def protect(text: str) -> tuple[str, dict[str, str]]:
    literals: dict[str, str] = {}
    reserved = set(_MARKER.findall(text))
    index = 0

    def marker(match: re.Match[str]) -> str:
        nonlocal index
        index += 1
        while f"XQ{index}" in reserved:
            index += 1
        key = f"XQ{index}"
        literals[key] = match[0]
        return key

    pattern = (
        re.compile(f"{_MARKER.pattern}|{_TECHNICAL.pattern}")
        if reserved
        else _TECHNICAL
    )
    masked = pattern.sub(marker, text)
    return masked, literals


def restore(text: str, literals: dict[str, str]) -> str | None:
    markers = _MARKER.findall(text)
    if len(markers) != len(literals) or set(markers) != literals.keys():
        return None
    return _MARKER.sub(lambda match: literals[match[0]], text)


def split_prose(
    text: str, token_count: Callable[[str], int], max_tokens: int
) -> Iterator[str]:
    # Tokenize masked text, then map boundaries back to the original spans.
    masked, literals = protect(text)
    markers = list(_MARKER.finditer(masked)) if literals else []
    start = 0
    while start < len(masked):
        span = next(split_source(masked[start:], token_count, max_tokens))
        end = start + span.end
        for match in markers:
            if match.start() >= end:
                break
            if match.start() < end < match.end():
                end = match.start() if match.start() > start else match.end()
                break
        chunk = _MARKER.sub(
            lambda match: literals.get(match[0], match[0]), masked[start:end]
        )
        if chunk.strip():
            yield chunk
        start = end
