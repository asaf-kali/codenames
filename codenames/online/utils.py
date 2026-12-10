import logging  # noqa: D100
import time
from time import sleep
from typing import Callable  # noqa: UP035

from selenium.webdriver.remote.webelement import WebElement

log = logging.getLogger(__name__)
CLEAR = "\b\b\b\b\b"


class PollingTimeout(Exception):  # noqa: D101, N818
    def __init__(self, timeout_sec: float, started: float, passed: float):  # noqa: ANN204, D107
        self.timeout_sec = timeout_sec
        self.started = started
        self.passed = passed
        super().__init__(f"Polling timeout after {passed:.2f} seconds (timeout was {timeout_sec})")


def fill_input(element: WebElement, value: str):  # type: ignore[no-untyped-def]  # noqa: ANN201, D103
    element.send_keys(CLEAR)
    element.send_keys(CLEAR)
    sleep(0.1)
    element.send_keys(value)
    sleep(0.1)


def multi_click(element: WebElement, times: int = 3, warn: bool = False):  # type: ignore[no-untyped-def]  # noqa: ANN201, D103, FBT001, FBT002
    for _ in range(times):
        try:
            element.click()
            log.debug("Element clicked")
            sleep(0.1)
        except Exception:  # pylint: disable=broad-except  # noqa: BLE001
            if warn:
                log.debug("Failed to click, trying again...")


def poll_elements[T](  # noqa: D103
    element_getters: list[Callable[[], T]], timeout_sec: float = 15, poll_interval_sec: float = 0.5
) -> T:
    def safe_getter() -> T | None:
        for element_getter in element_getters:
            try:
                return element_getter()
            except Exception as e:  # pylint: disable=broad-except  # noqa: BLE001
                error_line = str(e).replace("\n", " ")
                log.debug(f"Element getter raised an error: {error_line}")  # noqa: G004
        return None

    start = time.time()
    while not (element := safe_getter()):
        log.debug("No element found, sleeping...")
        now = time.time()
        passed = now - start
        if passed >= timeout_sec:
            raise PollingTimeout(timeout_sec=timeout_sec, started=start, passed=passed)
        sleep(poll_interval_sec)
    log.debug("Element found")
    return element


def poll_condition(test: Callable[[], bool], timeout_sec: float = 5, poll_interval_sec: float = 0.2):  # type: ignore[no-untyped-def]  # noqa: ANN201, D103
    poll_elements(element_getters=[test], timeout_sec=timeout_sec, poll_interval_sec=poll_interval_sec)
