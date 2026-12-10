from __future__ import annotations  # noqa: D100

from codenames.duet.card import DuetColor
from codenames.generic.team import Team


class DuetTeam(Team):  # noqa: D101
    MAIN = "MAIN"

    @property
    def as_card_color(self) -> DuetColor:  # noqa: D102
        return DuetColor.GREEN  # Naive implementation
