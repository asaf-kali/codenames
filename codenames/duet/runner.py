from __future__ import annotations  # noqa: D100

import logging
from dataclasses import dataclass
from typing import Iterator  # noqa: UP035

from codenames.duet.board import DuetBoard  # noqa: TC001
from codenames.duet.player import DuetPlayer  # noqa: TC001
from codenames.duet.score import GameResult  # noqa: TC001
from codenames.duet.state import DuetGameState, DuetSide
from codenames.generic.exceptions import InvalidGuess
from codenames.generic.move import GivenGuess  # noqa: TC001
from codenames.generic.player import Operative, PlayerRole, Spymaster
from codenames.generic.runner import (
    SEPARATOR,
    ClueGivenSubscriber,
    GuessGivenSubscriber,
    TeamPlayers,
)
from codenames.utils.formatting import wrap

log = logging.getLogger(__name__)


@dataclass
class DuetGamePlayers:  # noqa: D101
    player_a: DuetPlayer
    player_b: DuetPlayer

    @property
    def team_a(self) -> TeamPlayers:  # noqa: D102
        return TeamPlayers(spymaster=self.player_a, operative=self.player_b)

    @property
    def team_b(self) -> TeamPlayers:  # noqa: D102
        return TeamPlayers(spymaster=self.player_b, operative=self.player_a)

    def __iter__(self) -> Iterator[DuetPlayer]:  # noqa: D105
        return iter([self.player_a, self.player_b])


class DuetGameRunner:  # noqa: D101
    def __init__(self, players: DuetGamePlayers, state: DuetGameState | None = None, board: DuetBoard | None = None):  # noqa: ANN204, D107
        self.players = players
        if (not state and not board) or (state and board):
            raise ValueError("Exactly one of state or board must be provided.")  # noqa: EM101, TRY003
        self.state = state or DuetGameState.from_board(board=board)  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
        self.clue_given_subscribers: list[ClueGivenSubscriber] = []
        self.guess_given_subscribers: list[GuessGivenSubscriber] = []

    @property
    def current_team(self) -> TeamPlayers:  # noqa: D102
        if self.state.current_playing_side == DuetSide.SIDE_A:
            return self.players.team_a
        return self.players.team_b

    @property
    def current_role(self) -> PlayerRole:  # noqa: D102
        return self.state.current_side_state.current_player_role

    def run_game(self) -> GameResult:  # noqa: D102
        self._notify_game_starts()  # type: ignore[no-untyped-call]
        result = self._run_rounds()
        suffix = "win!" if result.win else "lose!"
        log.info(f"{SEPARATOR}{result.reason}, you {suffix}")  # noqa: G004
        return result

    def _notify_game_starts(self):  # type: ignore[no-untyped-def]  # noqa: ANN202
        self.players.player_a.on_game_start(board=self.state.side_a.board)
        self.players.player_a.on_game_start(board=self.state.side_b.board.censored)
        self.players.player_b.on_game_start(board=self.state.side_b.board)
        self.players.player_b.on_game_start(board=self.state.side_a.board.censored)

    def _run_rounds(self) -> GameResult:
        while not self.state.is_game_over:
            self._run_side_turn()  # type: ignore[no-untyped-call]
        return self.state.game_result  # type: ignore  # noqa: PGH003

    def _run_side_turn(self):  # type: ignore[no-untyped-def]  # noqa: ANN202
        side_turn = self.state.current_playing_side
        log.info(f"{SEPARATOR}{wrap(side_turn)} turn.")  # noqa: G004
        team = self.current_team
        if not self.state.is_sudden_death:
            self._get_clue_from(spymaster=team.spymaster)
        while not self.state.is_game_over and self.current_role == PlayerRole.OPERATIVE:
            self._get_guess_from(operative=team.operative)
            # In sudden death, we get one guess per operative turn
            if self.state.is_sudden_death:
                break

    def _get_clue_from(self, spymaster: Spymaster):  # type: ignore[no-untyped-def, type-arg]  # noqa: ANN202
        state, dual_state = self.state.current_side_state, self.state.current_dual_state
        spymaster_state = state.get_spymaster_state(dual_state=dual_state)
        clue = spymaster.give_clue(game_state=spymaster_state)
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
        state, dual_state = self.state.current_side_state, self.state.current_dual_state
        operative_state = state.get_operative_state(dual_state=dual_state)
        while True:
            guess = operative.guess(game_state=operative_state)
            try:
                given_guess = self.state.process_guess(guess=guess)
            except InvalidGuess:
                continue
            for subscriber in self.guess_given_subscribers:
                subscriber(operative, guess)
            return given_guess
