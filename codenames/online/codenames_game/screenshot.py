import logging  # noqa: D100
import os
import time
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from codenames.online.codenames_game.adapter import CodenamesGamePlayerAdapter

log = logging.getLogger(__name__)


BAD_PATH_CHARS = {"\\", "/", ":", "*", "?", '"', "<", ">", "|", "\r", "\n"}
RUN_ID = 0
SCREENSHOT_COUNT = 0


def save_screenshot(adapter: "CodenamesGamePlayerAdapter", tag: str, raise_on_error: bool = False) -> str | None:  # noqa: D103, FBT001, FBT002
    try:
        global SCREENSHOT_COUNT  # pylint: disable=global-statement  # noqa: PLW0603
        SCREENSHOT_COUNT += 1
        run_dir = _run_dir()  # type: ignore[no-untyped-call]
        file_name = sanitize_for_path(f"{SCREENSHOT_COUNT:03d} {adapter.player} - {tag}.png")
        path = os.path.join(run_dir, file_name)  # noqa: PTH118
        path_abs = os.path.abspath(path)  # noqa: PTH100
        adapter.driver.save_screenshot(path_abs)
    except Exception as e:  # pylint: disable=broad-except
        if raise_on_error:
            raise
        log.warning(f"Failed to save screenshot: {e}")  # noqa: G004
        return None
    log.info(f"{adapter.log_prefix} Screenshot saved to {path_abs}")  # noqa: G004
    return path_abs


def sanitize_for_path(string: str) -> str:  # noqa: D103
    string = string.lower()
    for char in BAD_PATH_CHARS:
        string = string.replace(char, "")
    return string


def _run_dir():  # type: ignore[no-untyped-def]  # noqa: ANN202
    run_directory = os.path.join(".", "debug", str(RUN_ID))  # noqa: PTH118
    os.makedirs(run_directory, exist_ok=True)  # noqa: PTH103
    return run_directory


def reset_screenshot_run():  # type: ignore[no-untyped-def]  # noqa: ANN201, D103
    global RUN_ID  # pylint: disable=global-statement  # noqa: PLW0603
    RUN_ID = 10**10 - int(time.time())
    log.info(f"Run reset, new ID: {RUN_ID}")  # noqa: G004
    return RUN_ID


reset_screenshot_run()  # type: ignore[no-untyped-call]
