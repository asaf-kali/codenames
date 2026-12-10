from __future__ import annotations  # noqa: D100

import abc
import math
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Collection, Iterator  # noqa: UP035

from pydantic import BaseModel, field_validator

from codenames.generic.card import Card, CardColor, Cards, canonical_format
from codenames.generic.exceptions import CardNotFoundError

if TYPE_CHECKING:
    from beautifultable import BeautifulTable

LTR = "\u200e"

WordGroup = tuple[str, ...]


class Board[C: CardColor](BaseModel, abc.ABC):  # noqa: D101
    language: str
    cards: list[Card[C]]

    @field_validator("cards")
    @classmethod
    def convert_cards(cls, v: Any) -> list[Card[C]]:  # noqa: ANN401, D102
        return list(v)

    def __getitem__(self, item: int | str) -> Card:  # type: ignore[type-arg]  # noqa: D105
        if isinstance(item, str):
            item = self.find_card_index(item)
        if not isinstance(item, int):
            msg = f"Illegal index type for card: {item}"
            raise IndexError(msg)
        if item < 0 or item >= self.size:
            msg = f"Card index out of bounds: {item}"
            raise IndexError(msg)
        return self.cards[item]

    def __iter__(self) -> Iterator[Card[C]]:  # type: ignore  # noqa: D105, PGH003
        return iter(self.cards)

    def __len__(self) -> int:  # noqa: D105
        return self.size

    def __str__(self) -> str:  # noqa: D105
        return self.printable_string

    @property
    def size(self) -> int:  # noqa: D102
        return len(self.cards)

    @property
    def is_clean(self) -> bool:  # noqa: D102
        return all(not card.revealed for card in self.cards)

    @property
    def all_words(self) -> WordGroup:  # noqa: D102
        return tuple(card.formatted_word for card in self.cards)

    @property
    def all_reveals(self) -> tuple[bool, ...]:  # noqa: D102
        return tuple(card.revealed for card in self.cards)

    @property
    def revealed_card_indexes(self) -> tuple[int, ...]:  # noqa: D102
        return tuple(i for i, card in enumerate(self.cards) if card.revealed)

    @property
    def unrevealed_cards(self) -> Cards[C]:  # noqa: D102
        return tuple(card for card in self.cards if not card.revealed)

    @property
    def revealed_cards(self) -> Cards[C]:  # noqa: D102
        return tuple(card for card in self.cards if card.revealed)

    @property
    def censored(self) -> Board[C]:  # noqa: D102
        return self.__class__(language=self.language, cards=[card.censored for card in self.cards])

    @property
    def as_table(self) -> BeautifulTable:  # noqa: D102
        from beautifultable import (  # pylint: disable=import-outside-toplevel
            BeautifulTable,
        )

        table = BeautifulTable()
        cols, rows = two_integer_factors(self.size)
        for i in range(rows):
            start_index, end_index = i * cols, (i + 1) * cols
            row = self.cards[start_index:end_index]
            table.rows.append(row)
        return table

    @property
    def printable_string(self) -> str:  # noqa: D102
        table = self.as_table
        for row in table.rows:
            for i, card in enumerate(row):
                row[i] = LTR + str(card)
        return str(table)

    def cards_for_color(self, card_color: str) -> Cards[C]:  # noqa: D102
        return tuple(card for card in self.cards if card.color == card_color)

    def revealed_cards_for_color(self, card_color: str) -> Cards[C]:  # noqa: D102
        return tuple(card for card in self.cards if card.color == card_color and card.revealed)

    def unrevealed_cards_for_color(self, card_color: str) -> Cards[C]:  # noqa: D102
        return tuple(card for card in self.cards if card.color == card_color and not card.revealed)

    def find_card_index(self, word: str) -> int:  # noqa: D102
        formatted_word = canonical_format(word)
        try:
            return self.all_words.index(formatted_word)
        except ValueError as e:
            raise CardNotFoundError(word) from e

    def reset_state(self):  # type: ignore[no-untyped-def]  # noqa: ANN201, D102
        for card in self.cards:
            card.revealed = False


@dataclass
class Vocabulary:  # noqa: D101
    language: str
    words: Collection[str]


def two_integer_factors(n: int) -> tuple[int, int]:  # noqa: D103
    x = math.floor(math.sqrt(n))
    if x == 0:
        return 0, 0
    while n % x != 0:
        x -= 1
    return n // x, x
