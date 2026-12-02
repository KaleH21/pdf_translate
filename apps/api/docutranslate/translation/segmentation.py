import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass

_SENTENCE_END = re.compile(r"[.!?](?=\s)|\n")
_WORD_END = re.compile(r"\s+")
MAX_SOURCE_CHARACTERS = 4096


@dataclass(frozen=True, slots=True)
class SourceSegment:
    start: int
    end: int
    text: str


def _last_boundary(pattern: re.Pattern[str], text: str) -> int:
    last = 0
    for match in pattern.finditer(text):
        last = match.end()
    return last


def split_source(
    text: str, token_count: Callable[[str], int], max_tokens: int
) -> Iterator[SourceSegment]:
    """Yield contiguous source spans within the token budget."""
    if max_tokens < 1:
        raise ValueError("The input token budget must be positive")

    start = 0
    while start < len(text):
        size = min(len(text) - start, MAX_SOURCE_CHARACTERS)
        while token_count(text[start : start + size]) > max_tokens:
            if size == 1:
                raise ValueError(f"The token budget cannot fit source offset {start}")
            size //= 2

        if start + size < len(text):
            candidate = text[start : start + size]
            boundary = _last_boundary(_SENTENCE_END, candidate)
            if boundary < size // 2:
                boundary = _last_boundary(_WORD_END, candidate)
            if boundary and token_count(candidate[:boundary]) <= max_tokens:
                size = boundary

        end = start + size
        yield SourceSegment(start, end, text[start:end])
        start = end
