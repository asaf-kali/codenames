from __future__ import annotations  # noqa: D100

from dataclasses import dataclass
from typing import Callable  # noqa: UP035

from codenames.generic.move import Clue, Guess
from codenames.generic.player import Operative, Spymaster

SEPARATOR = "\n-----\n"
ClueGivenSubscriber = Callable[[Spymaster, Clue], None]  # type: ignore[type-arg]
GuessGivenSubscriber = Callable[[Operative, Guess], None]  # type: ignore[type-arg]


@dataclass(frozen=True)
class TeamPlayers:  # noqa: D101
    spymaster: Spymaster  # type: ignore[type-arg]
    operative: Operative  # type: ignore[type-arg]

    def __iter__(self):  # type: ignore[no-untyped-def]  # noqa: ANN204, D105
        return iter([self.spymaster, self.operative])

    def __post_init__(self):  # type: ignore[no-untyped-def]  # noqa: ANN204, D105
        if self.spymaster.team != self.operative.team:
            raise ValueError("Spymaster and Operative must be on the same team")  # noqa: EM101, TRY003
