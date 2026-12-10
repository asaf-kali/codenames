import logging  # noqa: D100

import pytest

from codenames.classic.board import ClassicBoard
from codenames.classic.team import ClassicTeam
from codenames.generic.board import two_integer_factors
from codenames.generic.exceptions import CardNotFoundError
from codenames.utils.vocabulary.languages import SupportedLanguage, get_vocabulary
from tests.classic.utils import constants

log = logging.getLogger(__name__)


def test_get_board_at_integer_index_returns_card(board_10: ClassicBoard):  # type: ignore[no-untyped-def]  # noqa: ANN201, D103
    card = board_10[0]
    assert card.word == "Card 0"  # noqa: S101


def test_get_board_at_negative_index_raises_error(board_10: ClassicBoard):  # type: ignore[no-untyped-def]  # noqa: ANN201, D103
    with pytest.raises(IndexError):
        _ = board_10[-1]


def test_get_board_at_upper_bound_index_raises_error(board_10: ClassicBoard):  # type: ignore[no-untyped-def]  # noqa: ANN201, D103
    with pytest.raises(IndexError):
        _ = board_10[10]


def test_get_board_at_existing_word_index_returns_card(board_10: ClassicBoard):  # type: ignore[no-untyped-def]  # noqa: ANN201, D103
    card = board_10["Card 0"]
    assert card.word == "Card 0"  # noqa: S101


def test_get_board_at_non_existing_word_raises_error(board_10: ClassicBoard):  # type: ignore[no-untyped-def]  # noqa: ANN201, D103
    with pytest.raises(CardNotFoundError):
        _ = board_10["foo"]


def test_get_board_at_float_index_raises_error(board_10: ClassicBoard):  # type: ignore[no-untyped-def]  # noqa: ANN201, D103
    with pytest.raises(IndexError):
        _ = board_10[1.1]  # type: ignore  # noqa: PGH003


def test_two_integer_factors():  # type: ignore[no-untyped-def]  # noqa: ANN201, D103
    x, y = two_integer_factors(25)
    assert x == 5  # noqa: PLR2004, S101
    assert y == 5  # noqa: PLR2004, S101

    x, y = two_integer_factors(30)
    assert x == 6  # noqa: PLR2004, S101
    assert y == 5  # noqa: PLR2004, S101

    x, y = two_integer_factors(17)
    assert x == 17  # noqa: PLR2004, S101
    assert y == 1  # noqa: S101


def test_str_is_printable_string(board_10: ClassicBoard, board_25: ClassicBoard):  # type: ignore[no-untyped-def]  # noqa: ANN201, D103
    assert str(board_10) == board_10.printable_string  # noqa: S101
    log.info("")
    log.info(board_10)

    assert str(board_25) == board_25.printable_string  # noqa: S101
    log.info("")
    log.info(board_25)

    log.info("")
    log.info(constants.hebrew_board().printable_string)


@pytest.mark.parametrize(
    "language",
    [
        "english",
        SupportedLanguage.HEBREW,
    ],
)
def test_basic_board_build(language: str):  # type: ignore[no-untyped-def]  # noqa: ANN201, D103
    vocabulary = get_vocabulary(language=language)
    board = ClassicBoard.from_vocabulary(vocabulary=vocabulary)
    _validate_standard_board(board)


def test_build_board_with_params():  # type: ignore[no-untyped-def]  # noqa: ANN201, D103
    vocabulary = get_vocabulary(language=SupportedLanguage.ENGLISH)
    board = ClassicBoard.from_vocabulary(
        vocabulary=vocabulary,
        board_size=17,
        assassin_amount=2,
        first_team=ClassicTeam.RED,
        seed=42,
    )
    assert len(board.cards) == 17  # noqa: PLR2004, S101
    assert len(board.revealed_cards) == 0  # noqa: S101
    assert len(board.red_cards) == 6  # noqa: PLR2004, S101
    assert len(board.blue_cards) == 5  # noqa: PLR2004, S101
    assert len(board.neutral_cards) == 4  # noqa: PLR2004, S101
    assert len(board.assassin_cards) == 2  # noqa: PLR2004, S101


def _validate_standard_board(board: ClassicBoard):  # type: ignore[no-untyped-def]  # noqa: ANN202
    assert len(board.cards) == 25  # noqa: PLR2004, S101
    assert len(board.revealed_cards) == 0  # noqa: S101
    assert len(board.red_cards) >= 8  # noqa: PLR2004, S101
    assert len(board.blue_cards) >= 8  # noqa: PLR2004, S101
    assert len(board.neutral_cards) == 7  # noqa: PLR2004, S101
    assert len(board.assassin_cards) == 1  # noqa: S101
