"""The pronunciation lexicon: whole words, any case, longest first, and what reaches the voice."""

from __future__ import annotations

from src.core.tts.lexicon import apply_lexicon

PAIRS = [("TTS", "tê tê ét"), ("AI", "ây ai"), ("Node.js", "nốt jây ét"), ("Hà Nội", "Hà Nội ơi")]


def test_whole_words_only_in_any_case() -> None:
    assert apply_lexicon("Hệ thống tts dùng AI.", PAIRS) == "Hệ thống tê tê ét dùng ây ai."
    assert apply_lexicon("MAIL, TTSX and said", PAIRS) == "MAIL, TTSX and said"  # inside other words: untouched


def test_punctuation_and_phrases_are_matched_literally() -> None:
    assert apply_lexicon("Dùng node.js (AI)!", PAIRS) == "Dùng nốt jây ét (ây ai)!"
    assert apply_lexicon("Đi Hà Nội", PAIRS) == "Đi Hà Nội ơi"
    assert apply_lexicon("nodexjs", PAIRS) == "nodexjs"  # the dot is a dot, not "any character"


def test_longest_entry_wins_and_empty_cases() -> None:
    assert apply_lexicon("AI TTS", [("AI", "a"), ("AI TTS", "cả cụm")]) == "cả cụm"
    assert apply_lexicon("", PAIRS) == "" and apply_lexicon("không có gì", []) == "không có gì"
