"""The administrators' pronunciation lexicon, applied to text just before it is sent to the voice.

"TTS" -> "tê tê ét". Whole words only, ignoring case, longest entry first. The entries are cached in memory for a short
time (and dropped at once when this process changes them), because every sentence of every book passes through here."""

from __future__ import annotations

import logging
import re
import time

from sqlalchemy import Engine

logger = logging.getLogger(__name__)

CACHE_SECONDS = 30  # another process (a second server) may have changed the lexicon

_cache: tuple[float, list[tuple[str, str]]] | None = None


def invalidate() -> None:
    """Forget the cached entries (call after changing the lexicon)."""
    global _cache
    _cache = None


def entries(engine: Engine | None = None) -> list[tuple[str, str]]:
    """(word, spoken) pairs. A database problem means "no lexicon", never a failed synthesis."""
    global _cache
    if _cache is not None and time.monotonic() - _cache[0] < CACHE_SECONDS:
        return _cache[1]
    try:
        from src.core.storage.db import get_db_engine
        from src.core.storage.repositories import SqlPronunciationRepository

        found = [(e["word"], e["spoken"]) for e in SqlPronunciationRepository(engine or get_db_engine()).list_all()]
    except Exception as exc:  # noqa: BLE001  (a missing table on an old database, a connection hiccup...)
        logger.warning("Pronunciation lexicon unavailable: %s", exc)
        return []
    _cache = (time.monotonic(), found)
    return found


def apply_lexicon(text: str, pairs: list[tuple[str, str]]) -> str:
    """`text` with each lexicon word replaced by how it is spoken."""
    if not pairs or not text:
        return text
    spoken = {word.lower(): said for word, said in pairs}
    pattern = "|".join(re.escape(w) for w in sorted(spoken, key=len, reverse=True))
    return re.sub(rf"(?<!\w)(?:{pattern})(?!\w)", lambda m: spoken[m.group(0).lower()], text, flags=re.IGNORECASE)
