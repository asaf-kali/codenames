import json  # noqa: D100

import pytest

from codenames.duet.board import DuetBoard
from codenames.duet.score import ASSASSIN_HIT, GAME_QUIT, TARGET_REACHED
from codenames.duet.state import DuetSideState
from codenames.generic.exceptions import GameIsOver, InvalidGuess, InvalidTurn
from codenames.generic.move import PASS_GUESS, QUIT_GAME, Clue, Guess
from codenames.generic.player import PlayerRole
from tests.duet.utils.moves import get_side_moves


def test_side_state_json_serialization_and_load(board_10: DuetBoard):  # type: ignore[no-untyped-def]  # noqa: ANN201, D103
    side_state = DuetSideState.from_board(board=board_10)
    side_state.process_clue(clue=Clue(word="A", card_amount=2))
    side_state.process_guess(guess=Guess(card_index=0))
    side_state.process_guess(guess=Guess(card_index=1))

    side_state_json = side_state.model_dump_json()
    side_state_dict = json.loads(side_state_json)
    side_state_from_json = DuetSideState.model_validate(side_state_dict)
    assert side_state_from_json == side_state  # noqa: S101
    assert side_state_dict == side_state.model_dump()  # noqa: S101


def test_side_state_win_flow(board_10: DuetBoard):  # type: ignore[no-untyped-def]  # noqa: ANN201, D103
    side_state = DuetSideState.from_board(board=board_10)
    assert side_state.current_player_role == PlayerRole.SPYMASTER  # noqa: S101
    assert get_side_moves(side_state) == []  # noqa: S101

    # Round 1
    side_state.process_clue(clue=Clue(word="Clue 1", card_amount=2))
    assert side_state.current_player_role == PlayerRole.OPERATIVE  # type: ignore[comparison-overlap]  # noqa: S101
    assert side_state.score.main.revealed == 0  # noqa: S101
    assert len(get_side_moves(side_state)) == 1  # noqa: S101

    side_state.process_guess(guess=Guess(card_index=0))  # Green - Correct
    assert side_state.current_player_role == PlayerRole.OPERATIVE  # noqa: S101
    assert side_state.score.main.revealed == 1  # noqa: S101
    assert len(get_side_moves(side_state)) == 2  # noqa: PLR2004, S101

    side_state.process_guess(guess=Guess(card_index=1))  # Green - Correct
    assert side_state.current_player_role == PlayerRole.OPERATIVE  # noqa: S101
    assert side_state.score.main.revealed == 2  # noqa: PLR2004, S101
    assert len(get_side_moves(side_state)) == 3  # noqa: PLR2004, S101

    with pytest.raises(InvalidGuess):  # Card already revealed
        side_state.process_guess(guess=Guess(card_index=1))

    side_state.process_guess(guess=Guess(card_index=PASS_GUESS))  # Pass
    assert side_state.current_player_role == PlayerRole.SPYMASTER  # noqa: S101
    assert side_state.score.main.revealed == 2  # noqa: PLR2004, S101
    assert len(get_side_moves(side_state)) == 4  # noqa: PLR2004, S101

    # Round 2
    side_state.process_clue(clue=Clue(word="Clue 2", card_amount=1))
    assert side_state.current_player_role == PlayerRole.OPERATIVE  # noqa: S101
    assert len(get_side_moves(side_state)) == 5  # noqa: PLR2004, S101

    side_state.process_guess(guess=Guess(card_index=5))  # Neutral - Incorrect
    assert side_state.current_player_role == PlayerRole.SPYMASTER  # noqa: S101
    assert side_state.score.main.revealed == 2  # noqa: PLR2004, S101
    assert len(get_side_moves(side_state)) == 6  # noqa: PLR2004, S101

    with pytest.raises(InvalidTurn):  # Not operative turn
        side_state.process_guess(guess=Guess(card_index=9))

    # Round 3
    side_state.process_clue(clue=Clue(word="Clue 3", card_amount=1))
    assert side_state.current_player_role == PlayerRole.OPERATIVE  # noqa: S101
    assert len(get_side_moves(side_state)) == 7  # noqa: PLR2004, S101

    side_state.process_guess(guess=Guess(card_index=2))  # Green - Correct
    assert side_state.current_player_role == PlayerRole.OPERATIVE  # noqa: S101
    assert side_state.score.main.revealed == 3  # noqa: PLR2004, S101
    assert len(get_side_moves(side_state)) == 8  # noqa: PLR2004, S101

    side_state.process_guess(guess=Guess(card_index=3))  # Green - Correct, win
    assert side_state.score.main.revealed == 4  # noqa: PLR2004, S101
    assert len(get_side_moves(side_state)) == 9  # noqa: PLR2004, S101
    assert side_state.game_result == TARGET_REACHED  # noqa: S101


def test_side_state_assassin_flow(board_10: DuetBoard):  # type: ignore[no-untyped-def]  # noqa: ANN201, D103
    side_state = DuetSideState.from_board(board=board_10)
    assert side_state.current_player_role == PlayerRole.SPYMASTER  # noqa: S101

    # Round 1
    side_state.process_clue(clue=Clue(word="Clue 1", card_amount=3))
    assert side_state.current_player_role == PlayerRole.OPERATIVE  # type: ignore[comparison-overlap]  # noqa: S101
    assert side_state.score.main.revealed == 0  # noqa: S101
    assert len(get_side_moves(side_state)) == 1  # noqa: S101

    side_state.process_guess(guess=Guess(card_index=0))  # Green - Correct
    assert side_state.current_player_role == PlayerRole.OPERATIVE  # noqa: S101
    assert side_state.score.main.revealed == 1  # noqa: S101
    assert len(get_side_moves(side_state)) == 2  # noqa: PLR2004, S101

    side_state.process_guess(guess=Guess(card_index=5))  # Neutral - Incorrect
    assert side_state.current_player_role == PlayerRole.SPYMASTER  # noqa: S101
    assert side_state.score.main.revealed == 1  # noqa: S101
    assert len(get_side_moves(side_state)) == 3  # noqa: PLR2004, S101

    # Round 2
    side_state.process_clue(clue=Clue(word="Clue 2", card_amount=1))
    assert side_state.current_player_role == PlayerRole.OPERATIVE  # noqa: S101
    assert len(get_side_moves(side_state)) == 4  # noqa: PLR2004, S101

    side_state.process_guess(guess=Guess(card_index=1))  # Green - Correct
    assert side_state.current_player_role == PlayerRole.OPERATIVE  # noqa: S101
    assert side_state.score.main.revealed == 2  # noqa: PLR2004, S101
    assert len(get_side_moves(side_state)) == 5  # noqa: PLR2004, S101

    side_state.process_guess(guess=Guess(card_index=2))  # Green - Correct
    assert side_state.current_player_role == PlayerRole.OPERATIVE  # noqa: S101
    assert side_state.score.main.revealed == 3  # noqa: PLR2004, S101
    assert len(get_side_moves(side_state)) == 6  # noqa: PLR2004, S101
    assert not side_state.is_game_over  # noqa: S101

    side_state.process_guess(guess=Guess(card_index=9))  # Assassin - Incorrect, lose
    assert side_state.score.main.revealed == 3  # noqa: PLR2004, S101
    assert len(get_side_moves(side_state)) == 7  # noqa: PLR2004, S101
    assert side_state.is_game_over  # noqa: S101
    assert side_state.game_result == ASSASSIN_HIT  # noqa: S101

    with pytest.raises(GameIsOver):
        side_state.process_clue(clue=Clue(word="Clue 3", card_amount=1))

    with pytest.raises(GameIsOver):
        side_state.process_guess(guess=Guess(card_index=3))


def test_side_state_spymaster_quit(board_10: DuetBoard):  # type: ignore[no-untyped-def]  # noqa: ANN201, D103
    side_state = DuetSideState.from_board(board=board_10)
    assert side_state.current_player_role == PlayerRole.SPYMASTER  # noqa: S101

    # Round 1
    side_state.process_clue(clue=Clue(word="Clue 1", card_amount=3))
    side_state.process_guess(guess=Guess(card_index=0))
    side_state.process_guess(guess=Guess(card_index=5))
    assert not side_state.is_game_over  # noqa: S101

    # Round 2
    side_state.process_clue(clue=Clue(word="Clue 2", card_amount=QUIT_GAME))
    assert side_state.is_game_over  # noqa: S101
    assert side_state.game_result == GAME_QUIT  # noqa: S101


def test_side_state_operator_quit(board_10: DuetBoard):  # type: ignore[no-untyped-def]  # noqa: ANN201, D103
    side_state = DuetSideState.from_board(board=board_10)
    assert side_state.current_player_role == PlayerRole.SPYMASTER  # noqa: S101

    # Round 1
    side_state.process_clue(clue=Clue(word="Clue 1", card_amount=3))
    side_state.process_guess(guess=Guess(card_index=0))
    assert not side_state.is_game_over  # noqa: S101
    side_state.process_guess(guess=Guess(card_index=QUIT_GAME))
    assert side_state.is_game_over  # noqa: S101
    assert side_state.game_result == GAME_QUIT  # noqa: S101
