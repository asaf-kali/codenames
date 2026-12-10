from __future__ import annotations  # noqa: D100

import abc

from pydantic import BaseModel

from codenames.generic.board import WordGroup  # noqa: TC001
from codenames.generic.card import Card, CardColor, canonical_format
from codenames.generic.team import Team
from codenames.utils.formatting import wrap

PASS_GUESS = -1
QUIT_GAME = -2


class Clue(BaseModel):  # noqa: D101
    word: str
    card_amount: int
    for_words: WordGroup | None = None

    def __str__(self) -> str:  # noqa: D105
        result = f"{wrap(self.word)} {wrap(self.card_amount)}"
        if self.for_words:
            result += f" for: {self.for_words}"
        return result


class GivenClue[T: Team](BaseModel, abc.ABC):  # noqa: D101
    word: str
    card_amount: int
    team: T

    def __str__(self) -> str:  # noqa: D105
        return f"{wrap(self.word)} {wrap(self.card_amount)}"

    def __hash__(self) -> int:  # noqa: D105
        return self.hash

    @property
    def hash(self) -> int:  # noqa: D102
        return hash(f"{self.formatted_word}{self.card_amount}")

    @property
    def formatted_word(self) -> str:  # noqa: D102
        return canonical_format(self.word)


class Guess(BaseModel):  # noqa: D101
    card_index: int


class GivenGuess[C: CardColor, T: Team](BaseModel, abc.ABC):  # noqa: D101
    guessed_card: Card[C]
    for_clue: GivenClue[T]

    def __str__(self) -> str:  # noqa: D105
        result = "correct!" if self.correct else "wrong!"
        return f"'{self.guessed_card}', {result}"

    @property
    def correct(self) -> bool:  # noqa: D102
        card_color = self.guessed_card.color
        if not card_color:
            msg = f"Card {self.guessed_card} has no color set"
            raise ValueError(msg)
        return self.for_clue.team.as_card_color == card_color

    @property
    def team(self) -> T:  # noqa: D102
        return self.for_clue.team
