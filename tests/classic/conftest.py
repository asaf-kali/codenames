import pytest  # noqa: D100

from codenames.classic.board import ClassicBoard
from tests.classic.utils import constants


@pytest.fixture
def board_10() -> ClassicBoard:  # noqa: D103
    return constants.board_10()


@pytest.fixture
def board_25() -> ClassicBoard:  # noqa: D103
    return constants.board_25()
