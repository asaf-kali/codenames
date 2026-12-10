from __future__ import annotations  # noqa: D100

import logging
from dataclasses import dataclass
from typing import Collection, Iterator  # noqa: UP035

from codenames.classic.board import ClassicBoard  # noqa: TC001
from codenames.classic.state import ClassicGameState
from codenames.classic.team import ClassicTeam
from codenames.classic.winner import Winner  # noqa: TC001
from codenames.generic.exceptions import InvalidGuess
from codenames.generic.move import GivenGuess  # noqa: TC001
from codenames.generic.player import Operative, Player, PlayerRole, Spymaster
from codenames.generic.runner import (
    SEPARATOR,
    ClueGivenSubscriber,
    GuessGivenSubscriber,
    TeamPlayers,
)
from codenames.utils.formatting import wrap

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class ClassicGamePlayers:  # noqa: D101
    blue_team: TeamPlayers
    red_team: TeamPlayers

    @staticmethod
    def from_collection(*players: Player) -> ClassicGamePlayers:  # type: ignore[type-arg]  # noqa: D102
        if len(players) != 4:  # noqa: PLR2004
            raise ValueError("There must be exactly 4 players")  # noqa: EM101, TRY003
        blue_team = find_team(players, team=ClassicTeam.BLUE)
        red_team = find_team(players, team=ClassicTeam.RED)
        return ClassicGamePlayers(blue_team=blue_team, red_team=red_team)

    @property
    def spymasters(self) -> tuple[Spymaster, Spymaster]:  # type: ignore[type-arg]  # noqa: D102
        return self.blue_team.spymaster, self.red_team.spymaster

    @property
    def operatives(self) -> tuple[Operative, Operative]:  # type: ignore[type-arg]  # noqa: D102
        return self.blue_team.operative, self.red_team.operative

    @property
    def all(self) -> tuple[Spymaster, Operative, Spymaster, Operative]:  # type: ignore[type-arg]  # noqa: D102
        return self.blue_team.spymaster, self.blue_team.operative, self.red_team.spymaster, self.red_team.operative

    def __iter__(self) -> Iterator[Player]:  # type: ignore[type-arg]  # noqa: D105
        return iter(self.all)

    def get_player(self, team: ClassicTeam, role: PlayerRole) -> Player:  # type: ignore[type-arg]  # noqa: D102
        team_players = self.blue_team if team == ClassicTeam.BLUE else self.red_team
        if role == PlayerRole.SPYMASTER:
            return team_players.spymaster
        return team_players.operative


class ClassicGameRunner:  # noqa: D101
    def __init__(  # noqa: ANN204, D107
        self,
        players: ClassicGamePlayers,
        state: ClassicGameState | None = None,
        board: ClassicBoard | None = None,
    ):
        self.players = players
        if not state:
            if not board:
                raise ValueError("Exactly one of state or board must be provided.")  # noqa: EM101, TRY003
            state = ClassicGameState.from_board(board=board)
        self.state = state
        self.clue_given_subscribers: list[ClueGivenSubscriber] = []
        self.guess_given_subscribers: list[GuessGivenSubscriber] = []

    @property
    def spymasters(self) -> tuple[Spymaster, Spymaster]:  # type: ignore[type-arg]  # noqa: D102
        return self.players.spymasters

    @property
    def operatives(self) -> tuple[Operative, Operative]:  # type: ignore[type-arg]  # noqa: D102
        return self.players.operatives

    @property
    def blue_team(self) -> TeamPlayers:  # noqa: D102
        return self.players.blue_team

    @property
    def red_team(self) -> TeamPlayers:  # noqa: D102
        return self.players.red_team

    @property
    def winner(self) -> Winner | None:  # noqa: D102
        return self.state.winner

    def run_game(self) -> Winner:  # noqa: D102
        self._notify_game_starts()  # type: ignore[no-untyped-call]
        winner = self._run_rounds()
        log.info(f"{SEPARATOR}{winner.reason.value}, {wrap(winner.team)} team wins!")  # noqa: G004
        return winner

    def _notify_game_starts(self):  # type: ignore[no-untyped-def]  # noqa: ANN202
        censored_board = self.state.board.censored
        for spymaster in self.spymasters:
            spymaster.on_game_start(board=self.state.board)
        for operative in self.operatives:
            operative.on_game_start(board=censored_board)

    def _run_rounds(self) -> Winner:
        while not self.state.is_game_over:
            current_team = self.blue_team if self.state.current_team == ClassicTeam.BLUE else self.red_team
            self._run_team_turn(team=current_team)
        return self.winner  # type: ignore  # noqa: PGH003

    def _run_team_turn(self, team: TeamPlayers):  # type: ignore[no-untyped-def]  # noqa: ANN202
        self._get_clue_from(spymaster=team.spymaster)
        while self.state.left_guesses > 0:
            self._get_guess_from(operative=team.operative)

    def _get_clue_from(self, spymaster: Spymaster):  # type: ignore[no-untyped-def, type-arg]  # noqa: ANN202
        log.info(f"{SEPARATOR}{wrap(self.state.current_team)} turn.")  # noqa: G004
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
                for subscriber in self.guess_given_subscribers:
                    subscriber(operative, guess)
                return given_guess  # noqa: TRY300
            except InvalidGuess:
                pass


def find_team(players: Collection[Player], team: ClassicTeam) -> TeamPlayers:  # type: ignore[type-arg]  # noqa: D103
    spymaster = operative = None
    for player in players:
        if player.team == team:
            if isinstance(player, Spymaster):
                spymaster = player
            elif isinstance(player, Operative):
                operative = player
            else:
                msg = f"Player {player} is not a Spymaster or Operative"
                raise ValueError(msg)
    if spymaster is None:
        msg = f"No Spymaster found for team {team}"
        raise ValueError(msg)
    if operative is None:
        msg = f"No Operative found for team {team}"
        raise ValueError(msg)
    return TeamPlayers(spymaster=spymaster, operative=operative)
