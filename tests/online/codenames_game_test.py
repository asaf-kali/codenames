from pathlib import Path

import pytest

from codenames.classic.runner import ClassicGamePlayers
from codenames.classic.team import ClassicTeam
from codenames.classic.winner import WinningReason
from codenames.online.codenames_game.runner import CodenamesGameRunner
from codenames.online.codenames_game.screenshot import reset_screenshot_run
from tests.classic.utils.types import ClassicCheaterOperator, ClassicCheaterSpymaster


def get_cheaters() -> ClassicGamePlayers:
    blue_spymaster = ClassicCheaterSpymaster(name="Yoda", team=ClassicTeam.BLUE, card_amount=5)
    red_spymaster = ClassicCheaterSpymaster(name="Einstein", team=ClassicTeam.RED, card_amount=1)
    blue_operative = ClassicCheaterOperator(name="Anakin", team=ClassicTeam.BLUE, spymaster=blue_spymaster)
    red_operative = ClassicCheaterOperator(name="Newton", team=ClassicTeam.RED, spymaster=red_spymaster)
    return ClassicGamePlayers.from_collection(blue_spymaster, blue_operative, red_spymaster, red_operative)


@pytest.mark.web
@pytest.mark.flaky(retries=3)
def test_full_codenames_game_flow():  # type: ignore[no-untyped-def]  # noqa: ANN201
    run_id = reset_screenshot_run()  # type: ignore[no-untyped-call]
    trace_dir = Path("debug") / str(run_id)
    players = get_cheaters()
    with CodenamesGameRunner(*players.spymasters, *players.operatives, show_host=False, trace_dir=trace_dir) as manager:
        runner = manager.auto_start()
        assert runner.winner is not None
        assert runner.winner.reason == WinningReason.TARGET_SCORE_REACHED
