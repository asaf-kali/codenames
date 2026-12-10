from __future__ import annotations  # noqa: D100

from dataclasses import dataclass
from typing import Callable  # noqa: UP035

from codenames.generic.move import Clue, Guess
from codenames.generic.player import Operative, Spymaster

SEPARATOR = "\n-----\n"
ClueGivenSubscriber = Callable[[Spymaster, Clue], None]
GuessGivenSubscriber = Callable[[Operative, Guess], None]


@dataclass(frozen=True)
class TeamPlayers:  # noqa: D101
    spymaster: Spymaster
    operative: Operative

    def __iter__(self):  # noqa: ANN204, D105
        return iter([self.spymaster, self.operative])

    def __post_init__(self):  # noqa: ANN204, D105
        if self.spymaster.team != self.operative.team:
            raise ValueError("Spymaster and Operative must be on the same team")  # noqa: EM101, TRY003
