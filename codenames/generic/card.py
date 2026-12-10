from __future__ import annotations  # noqa: D100

import abc
from enum import StrEnum

from pydantic import BaseModel, computed_field


class CardColor(StrEnum):  # noqa: D101
    @property
    def emoji(self) -> str:  # noqa: D102
        raise NotImplementedError


class Card[C: CardColor](BaseModel, abc.ABC):  # noqa: D101
    word: str
    color: C | None  # None for operatives.
    revealed: bool = False

    def __str__(self) -> str:  # noqa: D105
        result = self.word
        if self.color:
            result = f"{self.color.emoji} {self.word}"
        # result += " V" if self.revealed else " X"
        return result

    def __hash__(self):  # type: ignore[no-untyped-def]  # noqa: ANN204, D105
        return hash(f"{self.word}{self.color}{self.revealed}")

    @property
    def censored(self) -> Card[C]:  # noqa: D102
        if self.revealed:
            return self
        return self.__class__(word=self.word, color=None, revealed=self.revealed)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def formatted_word(self) -> str:  # noqa: D102
        return canonical_format(self.word)


type Cards[C: CardColor] = tuple[Card[C], ...]


def canonical_format(word: str) -> str:  # noqa: D103
    return word.replace("_", " ").strip().lower()
