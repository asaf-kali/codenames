from __future__ import annotations  # noqa: D100

import abc

from codenames.duet.card import DuetColor
from codenames.duet.state import DuetOperativeState, DuetSpymasterState
from codenames.duet.team import DuetTeam
from codenames.generic.player import Operative, Spymaster


class DuetSpymaster(Spymaster[DuetColor, DuetTeam, DuetSpymasterState], abc.ABC):  # noqa: D101
    pass


class DuetOperative(Operative[DuetColor, DuetTeam, DuetOperativeState], abc.ABC):  # noqa: D101
    pass


class DuetPlayer(DuetSpymaster, DuetOperative, abc.ABC):  # noqa: D101
    pass
