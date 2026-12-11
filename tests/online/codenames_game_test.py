from pathlib import Path

import pytest

from codenames.classic.winner import WinningReason
from codenames.online.codenames_game.adapter import TraceOptions
from codenames.online.codenames_game.runner import CodenamesGameRunner
from codenames.online.codenames_game.screenshot import reset_screenshot_run
from tests.classic.utils.cheaters import build_cheaters


@pytest.mark.web
@pytest.mark.flaky(retries=3)
def test_full_codenames_game_flow():  # type: ignore[no-untyped-def]  # noqa: ANN201
    run_id = reset_screenshot_run()  # type: ignore[no-untyped-call]
    trace = TraceOptions(dir=Path("debug") / str(run_id))
    players = build_cheaters()
    with CodenamesGameRunner(*players.spymasters, *players.operatives, show_host=False, trace=trace) as manager:
        runner = manager.auto_start()
        assert runner.winner is not None
        assert runner.winner.reason == WinningReason.TARGET_SCORE_REACHED
