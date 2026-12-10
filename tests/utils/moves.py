from dataclasses import dataclass  # noqa: D100

from codenames.generic.move import GivenClue, GivenGuess
from codenames.generic.player import PlayerRole
from codenames.generic.team import Team


@dataclass
class Move:  # noqa: D101
    @property
    def team_color(self) -> Team:  # noqa: D102
        raise NotImplementedError


@dataclass
class ClueMove(Move):  # noqa: D101
    given_clue: GivenClue  # type: ignore[type-arg]

    @property
    def team_color(self) -> Team:  # noqa: D102
        return self.given_clue.team  # type: ignore[no-any-return]


@dataclass
class GuessMove(Move):  # noqa: D101
    given_guess: GivenGuess  # type: ignore[type-arg]

    @property
    def team_color(self) -> Team:  # noqa: D102
        return self.given_guess.team  # type: ignore[no-any-return]


@dataclass
class PassMove(Move):  # noqa: D101
    team: Team

    @property
    def team_color(self) -> Team:  # noqa: D102
        return self.team


def get_moves(given_clues: list[GivenClue], given_guesses: list[GivenGuess], current_turn: PlayerRole) -> list[Move]:  # type: ignore[type-arg]  # noqa: D103
    guesses_by_clues = get_guesses_by_clues(given_clues=given_clues, given_guesses=given_guesses)
    moves: list[Move] = []
    for clue, guesses in guesses_by_clues.items():
        clue_move = ClueMove(given_clue=clue)
        moves.append(clue_move)
        for guess in guesses:
            guess_move = GuessMove(given_guess=guess)
            moves.append(guess_move)
        if len(guesses) == 0:
            moves.append(PassMove(team=clue.team))
            continue
        if len(guesses) < clue.card_amount + 1:
            last_guess = guesses[-1]
            if last_guess.correct:
                moves.append(PassMove(team=clue.team))
    if not moves:
        return moves
    last_move = moves[-1]
    if not isinstance(last_move, PassMove):
        return moves
    if current_turn == PlayerRole.OPERATIVE:
        moves = moves[:-1]
    return moves


def get_guesses_by_clues(  # noqa: D103
    given_clues: list[GivenClue],  # type: ignore[type-arg]
    given_guesses: list[GivenGuess],  # type: ignore[type-arg]
) -> dict[GivenClue, list[GivenGuess]]:  # type: ignore[type-arg]
    guesses_by_clues: dict[GivenClue, list[GivenGuess]] = {}  # type: ignore[type-arg]
    for clue in given_clues:
        guesses_by_clues[clue] = []
    for guess in given_guesses:
        guesses_by_clues[guess.for_clue].append(guess)
    return guesses_by_clues
