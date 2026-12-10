from typing import Iterable  # noqa: D100, UP035

from codenames.duet.card import DuetColor
from codenames.duet.player import DuetPlayer
from codenames.duet.state import DuetOperativeState, DuetSide, DuetSpymasterState
from codenames.duet.team import DuetTeam
from codenames.generic.move import Clue, Guess
from tests.utils.players.dictated import DictatedOperative, DictatedSpymaster


class DuetDictatedSpymaster(DictatedSpymaster[DuetColor, DuetTeam, DuetSpymasterState]):  # noqa: D101
    pass


class DuetDictatedOperative(DictatedOperative[DuetColor, DuetTeam, DuetOperativeState]):  # noqa: D101
    pass


class DictatedDuetPlayer(DuetPlayer):  # noqa: D101
    def __init__(  # noqa: ANN204, D107
        self,
        clues: Iterable[Clue],
        guesses: Iterable[Guess],
        side: DuetSide,
        auto_quit: bool = False,  # noqa: FBT001, FBT002
    ):
        super().__init__(name=f"Duet player {side}", team=DuetTeam.MAIN)
        self._spymaster = DuetDictatedSpymaster(
            clues=clues,
            team=DuetTeam.MAIN,
            auto_quit=auto_quit,
        )
        self._operative = DuetDictatedOperative(
            guesses=guesses,
            team=DuetTeam.MAIN,
            auto_quit=auto_quit,
        )

    def give_clue(self, game_state: DuetSpymasterState) -> Clue:  # noqa: D102
        return self._spymaster.give_clue(game_state=game_state)

    def guess(self, game_state: DuetOperativeState) -> Guess:  # noqa: D102
        return self._operative.guess(game_state=game_state)
