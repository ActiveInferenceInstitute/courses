"""Utilities for text processing and context management."""

import re
from typing import Generator

from .config import CHARS_PER_TOKEN_ESTIMATE, DEFAULT_CONTEXT_WINDOW


def estimate_tokens(text: str) -> int:
    """Estimate the number of tokens in a text string.

    Args:
        text: Input text.

    Returns:
        Estimated token count.
    """
    return int(len(text) / CHARS_PER_TOKEN_ESTIMATE)


def split_text_into_chunks(
    text: str,
    max_tokens: int = DEFAULT_CONTEXT_WINDOW,
    overlap_tokens: int = 100,
) -> Generator[str, None, None]:
    """Split text into chunks that fit within the context window.

    Prefer paragraph and sentence boundaries, then hard-wrap long spans.
    Each chunk is a slice of the input, including any overlap from the
    previous chunk. With no overlap, separators retain their original form.

    Args:
        text: Input text to split.
        max_tokens: Positive maximum estimated token count per chunk.
        overlap_tokens: Context carried into the next chunk. An overlap as
            large as the window or larger is reduced to half the window.

    Raises:
        ValueError: The window is empty or the overlap is negative.
    """
    max_chars = int(max_tokens * CHARS_PER_TOKEN_ESTIMATE)
    overlap_chars = int(overlap_tokens * CHARS_PER_TOKEN_ESTIMATE)
    if max_chars < 1 or overlap_chars < 0:
        raise ValueError("max_tokens must be positive and overlap_tokens non-negative")
    if overlap_chars >= max_chars:
        overlap_chars = max_chars // 2

    boundaries = (re.compile(r"\n[ \t]*\n"), re.compile(r"[.!?]\s+"))
    if not text.strip():
        return
    start = 0
    while start < len(text):
        end = min(start + max_chars, len(text))
        if end < len(text):
            # Only split beyond the overlap, so every window consumes new input.
            for pattern in boundaries:
                boundary = max(
                    (match.end() for match in pattern.finditer(text, start + overlap_chars, end)),
                    default=None,
                )
                if boundary is not None:
                    end = boundary
                    break

        chunk = text[start:end]
        # A no-overlap consumer must be able to reconstruct every separator,
        # including a blank window immediately after a full paragraph.
        if overlap_chars == 0 or chunk.strip():
            yield chunk
        if end == len(text):
            break
        start = end - overlap_chars
