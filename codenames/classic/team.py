from __future__ import annotations  # noqa: D100

from codenames.classic.color import ClassicColor
from codenames.generic.team import Team


class ClassicTeam(Team):  # noqa: D101
    BLUE = "BLUE"
    RED = "RED"

    @property
    def as_card_color(self) -> ClassicColor:  # noqa: D102
        return ClassicColor.BLUE if self == ClassicTeam.BLUE else ClassicColor.RED

    @property
    def opponent(self) -> ClassicTeam:  # noqa: D102
        return ClassicTeam.BLUE if self == ClassicTeam.RED else ClassicTeam.RED
