from enum import StrEnum  # noqa: D100

from pydantic import BaseModel

from codenames.classic.team import ClassicTeam


class WinningReason(StrEnum):  # noqa: D101
    TARGET_SCORE_REACHED = "Target score reached"
    OPPONENT_HIT_ASSASSIN = "Opponent hit assassin card"
    OPPONENT_QUIT = "Opponent quit"


class Winner(BaseModel):  # noqa: D101
    team: ClassicTeam
    reason: WinningReason

    def __str__(self) -> str:  # noqa: D105
        return f"{self.team} team ({self.reason.value})"
