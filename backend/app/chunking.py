"""Paragraph-aware chunking with sentence-level overlap."""

import re

_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def _split_long(paragraph: str, size: int) -> list[str]:
    """Split a paragraph longer than `size` on sentence boundaries (hard-cut as a last resort)."""
    pieces: list[str] = []
    for sentence in _SENTENCE_END.split(paragraph):
        while len(sentence) > size:
            pieces.append(sentence[:size])
            sentence = sentence[size:]
        if sentence:
            pieces.append(sentence)
    return pieces


def chunk_text(text: str, size: int = 800, overlap: int = 150) -> list[str]:
    text = text.replace("\r\n", "\n")
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]

    units: list[str] = []
    for p in paragraphs:
        units.extend(_split_long(p, size) if len(p) > size else [p])

    chunks: list[str] = []
    current: list[str] = []
    length = 0
    for unit in units:
        if current and length + len(unit) + 1 > size:
            chunks.append("\n".join(current))
            # Carry trailing sentences forward so a fact split across the boundary survives.
            tail = _SENTENCE_END.split(current[-1])
            carried: list[str] = []
            carried_len = 0
            for s in reversed(tail):
                if carried_len + len(s) > overlap:
                    break
                carried.insert(0, s)
                carried_len += len(s) + 1
            current = [" ".join(carried)] if carried else []
            length = carried_len
        current.append(unit)
        length += len(unit) + 1
    if current:
        chunks.append("\n".join(current))
    return chunks
