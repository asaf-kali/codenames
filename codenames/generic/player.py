from __future__ import annotations  # noqa: D100

import abc
from enum import StrEnum
from typing import TYPE_CHECKING

from codenames.generic.card import CardColor
from codenames.generic.state import OperativeState, SpymasterState
from codenames.generic.team import Team
from codenames.utils.formatting import camel_case_split

if TYPE_CHECKING:
    from codenames.generic.board import Board
    from codenames.generic.move import Clue, GivenClue, GivenGuess, Guess


class PlayerRole(StrEnum):  # noqa: D101
    SPYMASTER = "SPYMASTER"
    OPERATIVE = "OPERATIVE"

    @property
    def other(self) -> PlayerRole:  # noqa: D102
        return PlayerRole.SPYMASTER if self == PlayerRole.OPERATIVE else PlayerRole.OPERATIVE


class Player[C: CardColor, T: Team]:  # noqa: D101
    def __init__(self, name: str, team: T):  # noqa: ANN204, D107
        self.name = name
        self.team = team

    def __str__(self):  # type: ignore[no-untyped-def]  # noqa: ANN204, D105
        return f"{self.name} | {self.team.title()} {self.clazz}"

    @property
    def clazz(self) -> str:  # noqa: D102
        class_name = self.__class__.__name__
        split = camel_case_split(class_name)
        clazz = " ".join(split)
        return clazz  # noqa: RET504

    @property
    def is_human(self) -> bool:  # noqa: D102
        return False

    def on_game_start(self, board: Board[C]):  # type: ignore[no-untyped-def]  # noqa: ANN201, D102
        pass

    def on_clue_given(self, given_clue: GivenClue[T]):  # type: ignore[no-untyped-def]  # noqa: ANN201, D102
        pass

    def on_guess_given(self, given_guess: GivenGuess[C, T]):  # type: ignore[no-untyped-def]  # noqa: ANN201, D102
        pass


class Spymaster[C: CardColor, T: Team, S: SpymasterState](Player[C, T], abc.ABC):  # type: ignore[type-arg]  # noqa: D101
    @abc.abstractmethod
    def give_clue(self, game_state: S) -> Clue:  # noqa: D102
        raise NotImplementedError


class Operative[C: CardColor, T: Team, S: OperativeState](Player[C, T], abc.ABC):  # type: ignore[type-arg]  # noqa: D101
    @abc.abstractmethod
    def guess(self, game_state: S) -> Guess:  # noqa: D102
        raise NotImplementedError
