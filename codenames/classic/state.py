import logging  # noqa: D100
from typing import Any, Self

from pydantic import field_validator

from codenames.classic.board import ClassicBoard
from codenames.classic.color import ClassicColor
from codenames.classic.score import Score
from codenames.classic.team import ClassicTeam
from codenames.classic.types import ClassicCard, ClassicGivenClue, ClassicGivenGuess
from codenames.classic.winner import Winner, WinningReason
from codenames.generic.card import canonical_format
from codenames.generic.exceptions import (
    CardNotFoundError,
    GameIsOver,
    InvalidClue,
    InvalidGuess,
    InvalidTurn,
)
from codenames.generic.move import PASS_GUESS, QUIT_GAME, Clue, GivenClue, Guess
from codenames.generic.player import PlayerRole
from codenames.generic.state import (
    OperativeState,
    PlayerState,
    SpymasterState,
    TeamScore,
)
from codenames.utils.formatting import wrap

log = logging.getLogger(__name__)


class ClassicPlayerState(PlayerState[ClassicColor, ClassicTeam]):  # noqa: D101
    score: Score
    current_player_role: PlayerRole = PlayerRole.SPYMASTER

    @field_validator("board", mode="before")
    @classmethod
    def parse_board(cls, v: Any) -> ClassicBoard:  # noqa: ANN401, D102
        return ClassicBoard.model_validate(v)

    @field_validator("current_team", mode="before")
    @classmethod
    def parse_current_team(cls, v: Any) -> ClassicTeam:  # noqa: ANN401, D102
        return ClassicTeam(v)

    @field_validator("given_clues", mode="before")
    @classmethod
    def parse_given_clues(cls, v: Any) -> list[ClassicGivenClue]:  # noqa: ANN401, D102
        clues = [ClassicGivenClue.model_validate(value) for value in v]
        return clues  # noqa: RET504

    @field_validator("given_guesses", mode="before")
    @classmethod
    def parse_given_guesses(cls, v: Any) -> list[ClassicGivenGuess]:  # noqa: ANN401, D102
        guesses = [ClassicGivenGuess.model_validate(value) for value in v]
        return guesses  # noqa: RET504


class ClassicSpymasterState(ClassicPlayerState, SpymasterState[ClassicColor, ClassicTeam]):  # noqa: D101
    pass


class ClassicOperativeState(ClassicPlayerState, OperativeState[ClassicColor, ClassicTeam]):  # noqa: D101
    left_guesses: int


class ClassicGameState(ClassicSpymasterState):  # noqa: D101
    left_guesses: int = 0
    winner: Winner | None = None

    @classmethod
    def from_language(cls, language: str) -> Self:  # noqa: D102
        board = ClassicBoard.from_language(language)
        return cls.from_board(board=board)

    @classmethod
    def from_board(cls, board: ClassicBoard) -> Self:  # noqa: D102
        if not board.is_clean:
            raise ValueError("Board must be clean.")  # noqa: EM101, TRY003
        first_team = _determine_first_team(board)
        score = _build_score(board)
        return cls(
            board=board,
            score=score,
            current_team=first_team,
            current_player_role=PlayerRole.SPYMASTER,
        )

    @property
    def spymaster_state(self) -> ClassicSpymasterState:  # noqa: D102
        return ClassicSpymasterState(
            board=self.board,
            given_clues=self.given_clues,
            given_guesses=self.given_guesses,
            score=self.score,
            current_team=self.current_team,
            current_player_role=self.current_player_role,
            clues=self.clues,
        )

    @property
    def operative_state(self) -> ClassicOperativeState:  # noqa: D102
        return ClassicOperativeState(
            board=self.board.censored,
            given_clues=self.given_clues,
            given_guesses=self.given_guesses,
            score=self.score,
            current_team=self.current_team,
            current_player_role=self.current_player_role,
            left_guesses=self.left_guesses,
        )

    @property
    def last_given_clue(self) -> GivenClue:  # type: ignore[type-arg]  # noqa: D102
        return self.given_clues[-1]

    @property
    def is_game_over(self) -> bool:  # noqa: D102
        return self.winner is not None

    def process_clue(self, clue: Clue) -> ClassicGivenClue | None:  # noqa: D102
        if self.is_game_over:
            raise GameIsOver
        if self.current_player_role != PlayerRole.SPYMASTER:
            raise InvalidTurn("It's not the Spymaster's turn now!")  # noqa: EM101, TRY003
        self.clues.append(clue)
        if clue.card_amount == QUIT_GAME:
            log.info("Spymaster quit the game")
            self._team_quit()  # type: ignore[no-untyped-call]
            return None
        formatted_clue_word = canonical_format(clue.word)
        if formatted_clue_word in self.illegal_clue_words:
            raise InvalidClue("Clue word is on board or was already used!")  # noqa: EM101, TRY003
        given_clue = ClassicGivenClue(word=formatted_clue_word, card_amount=clue.card_amount, team=self.current_team)
        log.info(f"Spymaster: {wrap(clue.word)} {clue.card_amount} card(s)")  # noqa: G004
        self.given_clues.append(given_clue)
        self.left_guesses = given_clue.card_amount + 1
        self.current_player_role = PlayerRole.OPERATIVE
        return given_clue

    def process_guess(self, guess: Guess) -> ClassicGivenGuess | None:  # noqa: D102
        if self.is_game_over:
            raise GameIsOver
        if self.current_player_role != PlayerRole.OPERATIVE:
            raise InvalidTurn("It's not the Operative's turn now!")  # noqa: EM101, TRY003
        if guess.card_index == PASS_GUESS:
            log.info("Operative passed the turn")
            self._end_turn()
            return None
        if guess.card_index == QUIT_GAME:
            log.info("Operative quit the game")
            self._team_quit()  # type: ignore[no-untyped-call]
            return None
        guessed_card = self._reveal_guessed_card(guess)
        given_guess = ClassicGivenGuess(guessed_card=guessed_card, for_clue=self.last_given_clue)
        log.info(f"Operative: {given_guess}")  # noqa: G004
        self.given_guesses.append(given_guess)
        self._update_score(given_guess)
        if self.is_game_over:
            log.info("Winner found, turn is over")
            self._end_turn()
            return given_guess
        if not given_guess.correct:
            log.info("Operative wrong, turn is over")
            self._end_turn()
            return given_guess
        self.left_guesses -= 1
        if self.left_guesses > 0:
            return given_guess
        log.info("Turn is over")
        self._end_turn()
        return given_guess

    def _reveal_guessed_card(self, guess: Guess) -> ClassicCard:
        try:
            guessed_card = self.board[guess.card_index]
        except (IndexError, CardNotFoundError) as e:
            raise InvalidGuess("Given card index is out of range!") from e  # noqa: EM101, TRY003
        if guessed_card.revealed:
            raise InvalidGuess("Given card is already revealed!")  # noqa: EM101, TRY003
        guessed_card.revealed = True
        return guessed_card

    def _end_turn(self, switch_role: bool = True):  # type: ignore[no-untyped-def]  # noqa: ANN202, FBT001, FBT002
        self.left_guesses = 0
        self.current_team = self.current_team.opponent
        if switch_role:
            self.current_player_role = self.current_player_role.other

    def _team_quit(self):  # type: ignore[no-untyped-def]  # noqa: ANN202
        winner_color = self.current_team.opponent
        self.winner = Winner(team=winner_color, reason=WinningReason.OPPONENT_QUIT)
        self._end_turn()

    def _update_score(self, given_guess: ClassicGivenGuess):  # type: ignore[no-untyped-def]  # noqa: ANN202
        card_color = given_guess.guessed_card.color
        if card_color == ClassicColor.NEUTRAL:
            return
        if card_color == ClassicColor.ASSASSIN:
            winner_color = given_guess.team.opponent
            self.winner = Winner(team=winner_color, reason=WinningReason.OPPONENT_HIT_ASSASSIN)
            return
        score_team = given_guess.team if given_guess.correct else given_guess.team.opponent
        game_ended = self.score.add_point(score_team)
        if game_ended:
            self.winner = Winner(team=score_team, reason=WinningReason.TARGET_SCORE_REACHED)


def _determine_first_team(board: ClassicBoard) -> ClassicTeam:
    if len(board.blue_cards) >= len(board.red_cards):
        return ClassicTeam.BLUE
    return ClassicTeam.RED


def _build_score(board: ClassicBoard) -> Score:
    blue_score = TeamScore(total=len(board.blue_cards), revealed=len(board.revealed_cards_for_color(ClassicColor.BLUE)))
    red_score = TeamScore(total=len(board.red_cards), revealed=len(board.revealed_cards_for_color(ClassicColor.RED)))
    score = Score(blue=blue_score, red=red_score)
    return score  # noqa: RET504
