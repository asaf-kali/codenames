from __future__ import annotations  # noqa: D100

import logging
from typing import Self

from pydantic import BaseModel

from codenames.generic.board import Board, WordGroup  # noqa: TC001
from codenames.generic.card import CardColor
from codenames.generic.move import Clue, GivenClue, GivenGuess  # noqa: TC001
from codenames.generic.team import Team

log = logging.getLogger(__name__)


class PlayerState[C: CardColor, T: Team](BaseModel):
    """
    Represents all the information that is available to any player
    """  # noqa: D200, D400, D415

    board: Board[C]
    current_team: T
    given_clues: list[GivenClue[T]] = []
    given_guesses: list[GivenGuess[C, T]] = []

    @property
    def given_clue_words(self) -> WordGroup:  # noqa: D102
        return tuple(clue.formatted_word for clue in self.given_clues)

    @property
    def illegal_clue_words(self) -> WordGroup:  # noqa: D102
        return *self.board.all_words, *self.given_clue_words


class SpymasterState[C: CardColor, T: Team](PlayerState[C, T]):
    """
    Represents all the information that is available to a Spymaster.
    """  # noqa: D200

    clues: list[Clue] = []


class OperativeState[C: CardColor, T: Team](PlayerState[C, T]):
    """
    Represents all the information that is available to an Operative.
    """  # noqa: D200

    @property
    def current_clue(self) -> GivenClue[T]:  # noqa: D102
        return self.given_clues[-1]

    @property
    def turn_guesses(self) -> list[GivenGuess[C, T]]:  # noqa: D102
        return [guess for guess in self.given_guesses if guess.for_clue == self.current_clue]


class TeamScore(BaseModel):  # noqa: D101
    total: int
    revealed: int

    @classmethod
    def new(cls, total: int) -> Self:  # noqa: D102
        return cls(total=total, revealed=0)

    @property
    def unrevealed(self) -> int:  # noqa: D102
        return self.total - self.revealed
