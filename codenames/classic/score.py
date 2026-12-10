from __future__ import annotations  # noqa: D100

from pydantic import BaseModel

from codenames.classic.team import ClassicTeam
from codenames.generic.state import TeamScore


class Score(BaseModel):  # noqa: D101
    blue: TeamScore
    red: TeamScore

    @staticmethod
    def new(blue: int, red: int) -> Score:  # noqa: D102
        return Score(blue=TeamScore.new(blue), red=TeamScore.new(red))

    def add_point(self, team: ClassicTeam) -> bool:  # noqa: D102
        team_score = self.blue if team == ClassicTeam.BLUE else self.red
        team_score.revealed += 1
        return team_score.unrevealed == 0
