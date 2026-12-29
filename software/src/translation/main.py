"""Main translation logic."""

import logging
import re
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Optional

from ..llm import OllamaClient, prompts
from ..llm.utils import split_text_into_chunks
from .config import DEFAULT_CHUNK_SIZE, DEFAULT_SOURCE_LANG
from . import utils

logger = logging.getLogger(__name__)

# Only a short, safely-filename-able language tag is allowed.  This blocks
# path traversal ("../../evil") and control characters from reaching the
# output filename or the LLM prompt.
_SAFE_LANG_RE = re.compile(r"^[A-Za-z][A-Za-z0-9-]{0,30}$")


def _translation_chunks(text: str) -> list[str]:
    """Every submitted span becomes output, so no context may be carried twice."""
    chunks = list(split_text_into_chunks(text, max_tokens=DEFAULT_CHUNK_SIZE, overlap_tokens=0))
    if text and not chunks:
        raise RuntimeError("No translatable text in nonempty source")
    return chunks


def _assemble_translation(chunks: list[str], replies: Iterable[object]) -> str:
    """Require one reply per text span. Copy separator-only spans verbatim."""
    translated = []
    responses = iter(replies)
    for i, source in enumerate(chunks):
        if not source.strip():
            translated.append(source)
            continue
        try:
            reply = next(responses)
        except StopIteration as exc:
            raise RuntimeError(f"Translation incomplete at chunk {i + 1}") from exc
        if not isinstance(reply, str) or not reply.strip():
            raise RuntimeError(f"Translation failed: empty result for chunk {i + 1}")
        prefix = source[: len(source) - len(source.lstrip())]
        suffix = source[len(source.rstrip()) :]
        translated.append(prefix + reply.strip() + suffix)
    sentinel = object()
    if next(responses, sentinel) is not sentinel:
        raise RuntimeError("Translation produced too many chunks")
    return "".join(translated)


def translate_text(
    text: str,
    target_lang: str,
    source_lang: str = DEFAULT_SOURCE_LANG,
    client: Optional[OllamaClient] = None,
) -> str:
    """Translate text using LLM.

    Args:
        text: Text to translate.
        target_lang: Target language code or name.
        source_lang: Source language name.
        client: Optional OllamaClient instance.

    Returns:
        Translated text.

    Raises:
        ValueError: If target_lang is unsafe.
        RuntimeError: If any chunk fails or produces no translation.
    """
    if not _SAFE_LANG_RE.match(target_lang or ""):
        raise ValueError(
            f"Unsafe target_lang {target_lang!r}: must be a plain language code/name ([A-Za-z0-9-])"
        )

    target_name = utils.get_language_name(target_lang)

    chunks = _translation_chunks(text)
    model = client if client is not None else OllamaClient()

    def replies() -> Iterator[object]:
        for i, chunk in enumerate(chunks, start=1):
            if not chunk.strip():
                continue
            logger.info("Translating chunk %d/%d to %s...", i, len(chunks), target_name)
            prompt = prompts.TRANSLATION_PROMPT.format(
                source_lang=source_lang,
                target_lang=target_name,
                text=chunk,
            )
            try:
                yield model.generate(prompt)
            except Exception as exc:
                raise RuntimeError(f"Translation failed for chunk {i}/{len(chunks)}") from exc

    return _assemble_translation(chunks, replies())


def translate_file(
    input_path: str,
    target_lang: str,
    output_path: Optional[str] = None,
    client: Optional[OllamaClient] = None,
    *,
    links_only: bool = False,
) -> str:
    """Translate a file.

    Args:
        input_path: Path to input file.
        target_lang: Target language code.
        output_path: Optional output path.
        client: Optional OllamaClient instance.
        links_only: Reuse an existing Markdown translation at output_path
            and replay destination preservation without calling the model.

    Returns:
        Path to translated file.

    Raises:
        ValueError: Markdown destinations cannot be matched safely.
    """
    input_file = Path(input_path)
    if not input_file.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    if not utils.validate_file_extension(input_file):
        logger.warning(
            f"File '{input_file.name}' has non-translatable extension "
            f"'{input_file.suffix}', proceeding anyway"
        )

    if not output_path:
        output_file = utils.get_output_path(input_file, target_lang)
    else:
        output_file = Path(output_path)

    logger.info(f"Translating {input_file} -> {output_file}")

    content = input_file.read_text(encoding="utf-8")
    if links_only:
        if (
            not output_path
            or input_file.suffix.lower() != ".md"
            or output_file.suffix.lower() != ".md"
        ):
            raise ValueError("Restoring links requires explicit Markdown input and output paths")
        translated_content = output_file.read_bytes().decode("utf-8")
    else:
        translated_content = translate_text(content, target_lang, client=client)

    if input_file.suffix.lower() == ".md":
        checked = utils.preserve_markdown_links(content, translated_content)
        if links_only and checked == translated_content:
            return str(output_file)
        translated_content = checked

    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_bytes(translated_content.encode("utf-8"))
    logger.info(f"Translation saved to {output_file}")

    return str(output_file)
