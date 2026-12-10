from __future__ import annotations  # noqa: D100

import logging
from typing import TYPE_CHECKING

from codenames.classic.player import ClassicOperative, ClassicPlayer, ClassicSpymaster
from codenames.classic.team import ClassicTeam  # noqa: TC001
from codenames.generic.move import Clue, Guess  # noqa: TC001
from codenames.generic.state import OperativeState, SpymasterState  # noqa: TC001

if TYPE_CHECKING:
    from codenames.online.codenames_game.adapter import CodenamesGamePlayerAdapter

log = logging.getLogger(__name__)


class Agent(ClassicPlayer):  # noqa: D101
    def __init__(self, name: str, team: ClassicTeam):  # noqa: ANN204, D107
        super().__init__(name, team)
        self.adapter: CodenamesGamePlayerAdapter | None = None

    def set_host_adapter(self, adapter: CodenamesGamePlayerAdapter):  # type: ignore[no-untyped-def]  # noqa: ANN201, D102
        self.adapter = adapter


class SpymasterAgent(Agent, ClassicSpymaster):  # noqa: D101
    def give_clue(self, game_state: SpymasterState) -> Clue:  # type: ignore[type-arg]  # noqa: ARG002, D102
        if not self.adapter:
            raise RuntimeError("SpymasterAgent.adapter is not set")  # noqa: EM101, TRY003
        return self.adapter.poll_clue_given()


class OperativeAgent(Agent, ClassicOperative):  # noqa: D101
    def guess(self, game_state: OperativeState) -> Guess:  # type: ignore[type-arg]  # noqa: D102
        if not self.adapter:
            raise RuntimeError("OperativeAgent.adapter is not set")  # noqa: EM101, TRY003
        return self.adapter.poll_guess_given(game_state=game_state)
