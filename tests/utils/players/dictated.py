from typing import Iterable, NamedTuple  # noqa: D100, UP035

from codenames.generic.card import CardColor
from codenames.generic.exceptions import QuitGame
from codenames.generic.move import Clue, Guess
from codenames.generic.player import Operative, Player, Spymaster
from codenames.generic.state import OperativeState, SpymasterState
from codenames.generic.team import Team


class UnexpectedEndOfInput(Exception):  # noqa: D101, N818
    def __init__(self, player: Player):  # type: ignore[type-arg]  # noqa: ANN204, D107
        self.player = player


class DictatedSpymaster[C: CardColor, T: Team, S: SpymasterState](Spymaster[C, T, S]):  # type: ignore[type-arg]  # noqa: D101
    def __init__(  # noqa: ANN204, D107
        self,
        clues: Iterable[Clue],
        team: T,
        name: str = "Test Spymaster",
        auto_quit: bool = False,  # noqa: FBT001, FBT002
    ):
        super().__init__(name=name, team=team)
        self.clues = list(clues)
        self.current_index = 0
        self.auto_quit = auto_quit

    def give_clue(self, game_state: SpymasterState) -> Clue:  # type: ignore[type-arg]  # noqa: ARG002, D102
        if self.current_index >= len(self.clues):
            if self.auto_quit:
                raise QuitGame(self)
            raise UnexpectedEndOfInput(self)
        clue = self.clues[self.current_index]
        self.current_index += 1
        return clue


class DictatedOperative[C: CardColor, T: Team, S: OperativeState](Operative[C, T, S]):  # type: ignore[type-arg]  # noqa: D101
    def __init__(  # noqa: ANN204, D107
        self,
        guesses: Iterable[Guess],
        team: T,
        name: str = "Test Operative",
        auto_quit: bool = False,  # noqa: FBT001, FBT002
    ):
        super().__init__(name=name, team=team)
        self.guesses = list(guesses)
        self.current_index = 0
        self.auto_quit = auto_quit

    def guess(self, game_state: OperativeState) -> Guess:  # type: ignore[type-arg]  # noqa: ARG002, D102
        if self.current_index >= len(self.guesses):
            if self.auto_quit:
                raise QuitGame(self)
            raise UnexpectedEndOfInput(self)
        guess = self.guesses[self.current_index]
        self.current_index += 1
        return guess


class DictatedTurn(NamedTuple):  # noqa: D101
    clue: Clue
    guesses: list[int]
