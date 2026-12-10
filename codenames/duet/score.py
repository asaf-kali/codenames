from __future__ import annotations  # noqa: D100

from pydantic import BaseModel, ConfigDict

from codenames.generic.state import TeamScore


class Score(BaseModel):  # noqa: D101
    main: TeamScore

    @staticmethod
    def new(green: int) -> Score:  # noqa: D102
        return Score(main=TeamScore.new(green))

    def add_point(self) -> bool:  # noqa: D102
        self.main.revealed += 1
        return self.target_reached

    @property
    def target_reached(self) -> bool:  # noqa: D102
        return self.main.revealed == self.main.total


class GameResult(BaseModel):  # noqa: D101
    model_config = ConfigDict(frozen=True)
    win: bool
    reason: str


TARGET_REACHED = GameResult(win=True, reason="Target score reached")
ASSASSIN_HIT = GameResult(win=False, reason="Assassin card was hit")
GAME_QUIT = GameResult(win=False, reason="Team quit the game")
TIMER_TOKENS_DEPLETED = GameResult(win=False, reason="Timer tokens depleted")
MISTAKE_LIMIT_REACHED = GameResult(win=False, reason="Mistake limit reached")
