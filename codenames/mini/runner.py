from __future__ import annotations  # noqa: D100

import logging

from codenames.duet.board import DuetBoard  # noqa: TC001
from codenames.duet.score import GameResult  # noqa: TC001
from codenames.generic.exceptions import InvalidGuess
from codenames.generic.move import GivenGuess  # noqa: TC001
from codenames.generic.player import Operative, PlayerRole, Spymaster
from codenames.generic.runner import (
    SEPARATOR,
    ClueGivenSubscriber,
    GuessGivenSubscriber,
    TeamPlayers,
)
from codenames.mini.state import MiniGameState

log = logging.getLogger(__name__)


class MiniGameRunner:  # noqa: D101
    def __init__(self, players: TeamPlayers, state: MiniGameState | None = None, board: DuetBoard | None = None):  # noqa: ANN204, D107
        self.players = players
        if (not state and not board) or (state and board):
            raise ValueError("Exactly one of state or board must be provided.")  # noqa: EM101, TRY003
        self.state = state or MiniGameState.from_board(board=board)  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
        self.clue_given_subscribers: list[ClueGivenSubscriber] = []
        self.guess_given_subscribers: list[GuessGivenSubscriber] = []

    @property
    def spymaster(self) -> Spymaster:  # type: ignore[type-arg]  # noqa: D102
        return self.players.spymaster

    @property
    def operative(self) -> Operative:  # type: ignore[type-arg]  # noqa: D102
        return self.players.operative

    @property
    def current_role(self) -> PlayerRole:  # noqa: D102
        return self.state.current_player_role

    def run_game(self) -> GameResult:  # noqa: D102
        self._notify_game_starts()  # type: ignore[no-untyped-call]
        result = self._run_rounds()
        suffix = "win!" if result.win else "lose!"
        log.info(f"{SEPARATOR}{result.reason}, you {suffix}")  # noqa: G004
        return result

    def _notify_game_starts(self):  # type: ignore[no-untyped-def]  # noqa: ANN202
        self.spymaster.on_game_start(board=self.state.board)
        self.operative.on_game_start(board=self.state.board.censored)

    def _run_rounds(self) -> GameResult:
        while not self.state.is_game_over:
            self._run_turn()  # type: ignore[no-untyped-call]
        return self.state.game_result  # type: ignore  # noqa: PGH003

    def _run_turn(self):  # type: ignore[no-untyped-def]  # noqa: ANN202
        if not self.state.is_sudden_death:
            self._get_clue_from(spymaster=self.spymaster)
        while not self.state.is_game_over and self.current_role == PlayerRole.OPERATIVE:
            self._get_guess_from(operative=self.operative)

    def _get_clue_from(self, spymaster: Spymaster):  # type: ignore[no-untyped-def, type-arg]  # noqa: ANN202
        clue = spymaster.give_clue(game_state=self.state.spymaster_state)
        for subscriber in self.clue_given_subscribers:
            subscriber(spymaster, clue)
        given_clue = self.state.process_clue(clue=clue)
        if given_clue is None:
            return
        for player in self.players:
            player.on_clue_given(given_clue=given_clue)

    def _get_guess_from(self, operative: Operative):  # type: ignore[no-untyped-def, type-arg]  # noqa: ANN202
        given_guess = self._get_guess_until_valid(operative)
        if given_guess is None:
            return
        for player in self.players:
            player.on_guess_given(given_guess=given_guess)

    def _get_guess_until_valid(self, operative: Operative) -> GivenGuess | None:  # type: ignore[type-arg]
        while True:
            guess = operative.guess(game_state=self.state.operative_state)
            try:
                given_guess = self.state.process_guess(guess=guess)
            except InvalidGuess:
                continue
            for subscriber in self.guess_given_subscribers:
                subscriber(operative, guess)
            return given_guess
