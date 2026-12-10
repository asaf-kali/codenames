from __future__ import annotations  # noqa: D100

import logging
from enum import StrEnum
from typing import Any, Self

from pydantic import BaseModel, field_validator

from codenames.duet.board import DuetBoard
from codenames.duet.card import DuetColor
from codenames.duet.score import (
    ASSASSIN_HIT,
    GAME_QUIT,
    MISTAKE_LIMIT_REACHED,
    TARGET_REACHED,
    TIMER_TOKENS_DEPLETED,
    GameResult,
    Score,
)
from codenames.duet.team import DuetTeam
from codenames.duet.types import DuetCard, DuetGivenClue, DuetGivenGuess
from codenames.generic.board import WordGroup  # noqa: TC001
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
from codenames.generic.state import OperativeState, PlayerState, SpymasterState
from codenames.utils.formatting import wrap

log = logging.getLogger(__name__)


class DuetPlayerState(PlayerState[DuetColor, DuetTeam]):  # type: ignore[override]  # noqa: D101
    board: DuetBoard  # ty: ignore[incompatible-mutable-override]
    score: Score
    current_player_role: PlayerRole = PlayerRole.SPYMASTER
    current_team: DuetTeam = DuetTeam.MAIN
    dual_given_words: list[str] = []  # noqa: RUF012

    @property
    def illegal_clue_words(self) -> WordGroup:  # noqa: D102
        base = super().illegal_clue_words
        return *base, *self.dual_given_words

    @field_validator("board", mode="before")
    @classmethod
    def parse_board(cls, v: Any) -> DuetBoard:  # noqa: ANN401, D102
        return DuetBoard.model_validate(v)

    @field_validator("current_team", mode="before")
    @classmethod
    def parse_current_team(cls, v: Any) -> DuetTeam:  # noqa: ANN401, D102
        return DuetTeam(v)

    @field_validator("given_clues", mode="before")
    @classmethod
    def parse_given_clues(cls, v: Any) -> list[DuetGivenClue]:  # noqa: ANN401, D102
        clues = [DuetGivenClue.model_validate(value) for value in v]
        return clues  # noqa: RET504

    @field_validator("given_guesses", mode="before")
    @classmethod
    def parse_given_guesses(cls, v: Any) -> list[DuetGivenGuess]:  # noqa: ANN401, D102
        guesses = [DuetGivenGuess.model_validate(value) for value in v]
        return guesses  # noqa: RET504


class DuetSpymasterState(DuetPlayerState, SpymasterState[DuetColor, DuetTeam]):  # type: ignore[override]  # noqa: D101
    dual_state: DuetOperativeState | None = None


class DuetOperativeState(DuetPlayerState, OperativeState[DuetColor, DuetTeam]):  # type: ignore[override]  # noqa: D101
    dual_state: DuetSpymasterState | None = None


class DuetSideState(DuetSpymasterState):  # type: ignore[override]  # noqa: D101
    game_result: GameResult | None = None

    @classmethod
    def from_board(cls, board: DuetBoard) -> Self:  # noqa: D102
        score = Score.new(green=len(board.green_cards))
        return cls(board=board, score=score)

    @property
    def last_given_clue(self) -> GivenClue:  # type: ignore[type-arg]  # noqa: D102
        return self.given_clues[-1]

    @property
    def is_game_over(self) -> bool:  # noqa: D102
        return self.game_result is not None

    @property
    def spymaster_state(self) -> DuetSpymasterState:  # noqa: D102
        return self.get_spymaster_state(None)

    @property
    def operative_state(self) -> DuetOperativeState:  # noqa: D102
        return self.get_operative_state(None)

    def process_clue(self, clue: Clue) -> DuetGivenClue | None:  # noqa: D102
        if self.is_game_over:
            raise GameIsOver
        if self.current_player_role != PlayerRole.SPYMASTER:
            raise InvalidTurn("It's not the Spymaster's turn now!")  # noqa: EM101, TRY003
        self.clues.append(clue)
        if clue.card_amount == QUIT_GAME:
            log.info("Spymaster quit the game")
            self._quit()  # type: ignore[no-untyped-call]
            return None
        formatted_clue_word = canonical_format(clue.word)
        if formatted_clue_word in self.illegal_clue_words:
            raise InvalidClue("Clue word is on board or was already used!")  # noqa: EM101, TRY003
        given_clue = DuetGivenClue(word=formatted_clue_word, card_amount=clue.card_amount, team=self.current_team)
        log.info(f"Spymaster: {wrap(clue.word)} {wrap(clue.card_amount)} card(s)")  # noqa: G004
        self.given_clues.append(given_clue)
        self.current_player_role = PlayerRole.OPERATIVE
        return given_clue

    def process_guess(self, guess: Guess) -> DuetGivenGuess | None:  # noqa: D102
        if self.is_game_over:
            raise GameIsOver
        if self.current_player_role != PlayerRole.OPERATIVE:
            raise InvalidTurn("It's not the Operative's turn now!")  # noqa: EM101, TRY003
        if guess.card_index == PASS_GUESS:
            log.info("Operative passed the turn")
            self._end_turn()  # type: ignore[no-untyped-call]
            return None
        if guess.card_index == QUIT_GAME:
            log.info("Operative quit the game")
            self._quit()  # type: ignore[no-untyped-call]
            return None
        guessed_card = self._reveal_guessed_card(guess)
        given_guess = DuetGivenGuess(guessed_card=guessed_card, for_clue=self.last_given_clue)
        log.info(f"Operative: {given_guess}")  # noqa: G004
        self.given_guesses.append(given_guess)
        self._update_score(card_color=given_guess.guessed_card.color)  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
        if given_guess.correct:
            return given_guess
        log.info("Operative wrong, turn is over")
        self._end_turn()  # type: ignore[no-untyped-call]
        return given_guess

    def dual_card_revealed(self, guess: Guess):  # type: ignore[no-untyped-def]  # noqa: ANN201, D102
        card = self.board[guess.card_index]
        if card.revealed:
            assert card.color != DuetColor.GREEN  # This should not happen  # noqa: S101
            return
        if card.color == DuetColor.GREEN:
            self._update_score(card_color=DuetColor.GREEN)
        card.color = DuetColor.IRRELEVANT  # This is a hack, but effectively what happens
        card.revealed = True

    def get_spymaster_state(self, dual_state: DuetSideState | None) -> DuetSpymasterState:  # noqa: D102
        dual_player_state = dual_state.get_operative_state(None) if dual_state else None
        return DuetSpymasterState(
            board=self.board,
            given_clues=self.given_clues,
            given_guesses=self.given_guesses,
            score=self.score,
            current_team=self.current_team,
            current_player_role=self.current_player_role,
            clues=self.clues,
            dual_given_words=self.dual_given_words,
            dual_state=dual_player_state,
        )

    def get_operative_state(self, dual_state: DuetSideState | None) -> DuetOperativeState:  # noqa: D102
        dual_player_state = dual_state.get_spymaster_state(None) if dual_state else None
        return DuetOperativeState(
            board=DuetBoard.cast(self.board.censored),
            given_clues=self.given_clues,
            given_guesses=self.given_guesses,
            score=self.score,
            current_team=self.current_team,
            current_player_role=self.current_player_role,
            dual_given_words=self.dual_given_words,
            dual_state=dual_player_state,
        )

    def _reveal_guessed_card(self, guess: Guess) -> DuetCard:
        try:
            guessed_card = self.board[guess.card_index]
        except (IndexError, CardNotFoundError) as e:
            raise InvalidGuess("Given card index is out of range!") from e  # noqa: EM101, TRY003
        if guessed_card.revealed:
            raise InvalidGuess("Given card is already revealed!")  # noqa: EM101, TRY003
        guessed_card.revealed = True
        return guessed_card

    def _end_turn(self):  # type: ignore[no-untyped-def]  # noqa: ANN202
        self.current_player_role = self.current_player_role.other

    def _quit(self):  # type: ignore[no-untyped-def]  # noqa: ANN202
        self.game_result = GAME_QUIT
        self._end_turn()  # type: ignore[no-untyped-call]

    def _update_score(self, card_color: DuetColor):  # type: ignore[no-untyped-def]  # noqa: ANN202
        if card_color == DuetColor.NEUTRAL:
            return
        if card_color == DuetColor.ASSASSIN:
            self.game_result = ASSASSIN_HIT
            return
        game_ended = self.score.add_point()
        if game_ended:
            self.game_result = TARGET_REACHED


class DuetSide(StrEnum):  # noqa: D101
    SIDE_A = "SIDE_A"
    SIDE_B = "SIDE_B"

    @property
    def opposite(self) -> DuetSide:  # noqa: D102
        return DuetSide.SIDE_B if self == DuetSide.SIDE_A else DuetSide.SIDE_A


class DuetGameState(BaseModel):  # noqa: D101
    side_a: DuetSideState
    side_b: DuetSideState
    current_playing_side: DuetSide = DuetSide.SIDE_A
    timer_tokens: int = 9
    allowed_mistakes: int = 9

    @classmethod
    def from_board(cls, board: DuetBoard) -> DuetGameState:  # noqa: D102
        dual_board = DuetBoard.dual_board(board=board)
        return cls.from_boards(board_a=board, board_b=dual_board)

    @classmethod
    def from_boards(cls, board_a: DuetBoard, board_b: DuetBoard) -> DuetGameState:  # noqa: D102
        if not board_a.is_clean or not board_b.is_clean:
            raise ValueError("Boards must be clean.")  # noqa: EM101, TRY003
        side_a = DuetSideState.from_board(board_a)
        side_b = DuetSideState.from_board(board_b)
        return cls(side_a=side_a, side_b=side_b)

    @property
    def game_result(self) -> GameResult | None:  # noqa: D102, PLR0911
        # If the timer runs out, the game is lost
        if self.timer_tokens < 0:
            return TIMER_TOKENS_DEPLETED
        if self.allowed_mistakes == 0:
            return MISTAKE_LIMIT_REACHED
        result_a, result_b = self.side_a.game_result, self.side_b.game_result
        # If no side has a result, the game is still ongoing
        if not result_a and not result_b:
            return None
        # If any side has lost, the game is lost
        if result_a and not result_a.win:
            return result_a
        if result_b and not result_b.win:
            return result_b
        # Otherwise, if only one side one, the game is still ongoing
        if not result_a or not result_b:
            return None
        # Otherwise, both sides, finished, no one lost, means the game is won
        assert result_a.win  # noqa: S101
        assert result_b.win  # noqa: S101
        return TARGET_REACHED

    @property
    def is_sudden_death(self) -> bool:  # noqa: D102
        return self.timer_tokens == 0

    @property
    def is_game_over(self) -> bool:  # noqa: D102
        return self.game_result is not None

    @property
    def current_side_state(self) -> DuetSideState:  # noqa: D102
        return self.side_a if self.current_playing_side == DuetSide.SIDE_A else self.side_b

    @property
    def current_dual_state(self) -> DuetSideState:  # noqa: D102
        return self.side_b if self.current_playing_side == DuetSide.SIDE_A else self.side_a

    def process_clue(self, clue: Clue) -> DuetGivenClue | None:  # noqa: D102
        side_state = self.current_side_state
        given_clue = side_state.process_clue(clue)
        if given_clue:
            self.current_dual_state.dual_given_words.append(given_clue.formatted_word)
        return given_clue

    def process_guess(self, guess: Guess) -> DuetGivenGuess | None:  # noqa: D102
        given_guess = self.current_side_state.process_guess(guess)
        # If the guess is wrong or passed the turn, the timer is updated
        if not given_guess or not given_guess.correct:
            self._update_tokens(mistake=given_guess is not None)
            # If the other side did not win yet, it is their turn now
            if not self.current_dual_state.is_game_over:
                self.current_playing_side = self.current_playing_side.opposite
            return given_guess
        # If the guess is correct, the dual card is now irrelevant
        self.current_dual_state.dual_card_revealed(guess=guess)
        # If we reached our target score, and we are not in "sudden death", we consume a timer token
        if self.current_side_state.is_game_over and not self.is_sudden_death:
            self._update_tokens(mistake=False)
        # If we reached our target score, or we are in "sudden death", it is now the other side's turn
        if self.current_side_state.is_game_over or self.is_sudden_death:
            self.current_playing_side = self.current_playing_side.opposite
        return given_guess

    def _update_tokens(self, mistake: bool) -> None:  # noqa: FBT001
        if self.timer_tokens >= 0:
            self.timer_tokens -= 1
        if self.timer_tokens == 0:
            log.info("Timer tokens depleted! Entering sudden death")
            self.side_a.current_player_role = PlayerRole.OPERATIVE
            self.side_b.current_player_role = PlayerRole.OPERATIVE
        if not mistake:
            return
        self.allowed_mistakes -= 1
        if self.allowed_mistakes == 0:
            log.info("Mistake limit reached!")
