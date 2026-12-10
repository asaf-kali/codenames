import pytest  # noqa: D100

from codenames.duet.board import DuetBoard
from tests.duet.utils import constants


@pytest.fixture
def board_10() -> DuetBoard:  # noqa: D103
    return constants.board_10()


@pytest.fixture
def board_10_dual() -> DuetBoard:  # noqa: D103
    return constants.board_10_dual()


@pytest.fixture
def board_25() -> DuetBoard:  # noqa: D103
    return constants.board_25()
