from __future__ import annotations  # noqa: D100

from enum import StrEnum

from codenames.generic.board import Vocabulary
from codenames.utils.vocabulary.english import ENGLISH_WORDS
from codenames.utils.vocabulary.hebrew import HEBREW_WORDS


class SupportedLanguage(StrEnum):  # noqa: D101
    ENGLISH = "english"
    HEBREW = "hebrew"


def get_vocabulary(language: str) -> Vocabulary:  # noqa: D103
    language = language.lower()
    if language == SupportedLanguage.ENGLISH:
        return Vocabulary(language=language, words=ENGLISH_WORDS)
    if language == SupportedLanguage.HEBREW:
        return Vocabulary(language=language, words=HEBREW_WORDS)
    msg = f"Unknown language: {language}"
    raise NotImplementedError(msg)
