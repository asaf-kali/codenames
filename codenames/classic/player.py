from __future__ import annotations  # noqa: D100

import abc

from codenames.classic.color import ClassicColor
from codenames.classic.state import ClassicOperativeState, ClassicSpymasterState
from codenames.classic.team import ClassicTeam
from codenames.generic.player import Operative, Player, Spymaster


class ClassicPlayer(Player[ClassicColor, ClassicTeam]):  # noqa: D101
    pass


class ClassicSpymaster(Spymaster[ClassicColor, ClassicTeam, ClassicSpymasterState], abc.ABC):  # noqa: D101
    pass


class ClassicOperative(Operative[ClassicColor, ClassicTeam, ClassicOperativeState], abc.ABC):  # noqa: D101
    pass
