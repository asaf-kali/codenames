import pytest  # noqa: D100

from codenames.duet.board import DuetBoard
from tests.duet.utils import constants


@pytest.fixture
def board_10() -> DuetBoard:  # noqa: D103
    return constants.board_10()
