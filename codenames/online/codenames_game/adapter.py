from __future__ import annotations

import logging
import threading
from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING

from playwright.sync_api import Browser, BrowserContext, Locator, Page, Playwright, sync_playwright
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from codenames.classic.board import ClassicBoard
from codenames.generic.move import PASS_GUESS, Clue, Guess
from codenames.generic.player import Player, Spymaster
from codenames.online.codenames_game.agent import Agent
from codenames.online.codenames_game.card_parser import READ_CARDS_JS, ParsedCard, parse_cards
from codenames.online.codenames_game.screenshot import sanitize_for_path, save_screenshot
from codenames.utils.formatting import wrap

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

    from codenames.generic.state import OperativeState

log = logging.getLogger(__name__)

WEBAPP_URL = "https://codenames.game/"
ROOM_URL_GLOB = "**/r/**"
BOARD_SIZE = 25
MAX_NUMBERED_CLUE = 9  # Larger clue numbers are sent as "∞"
MIN_CLUE_LINES = 2  # Clue word and card amount
DEFAULT_TIMEOUT_MS = 15_000
ROOM_CREATION_TIMEOUT_MS = 30_000
TURN_TIMEOUT_MS = 180_000  # How long to wait for another player's move
CARD_SELECTOR = "article[style*='--CardColor']"
CLUE_SLOT_SELECTOR = "[data-match-slot='clue']"
CONFIRM_GUESS_SELECTOR = "button.green-gradient-light"
CARD_SELECT_ATTEMPTS = 3
CONFIRM_APPEAR_TIMEOUT_MS = 1_000  # Usually shows ~0.15s after the click

# Selecting a card shows a "tap to confirm" button over it; several cards can be selected at once.
# Returns the 1-based index of the confirm button over the given card, or 0 (falsy, keeps waiting) if there is none.
_CONFIRM_BUTTON_OVER_CARD_JS = f"""
cardDomIndex => {{
    const card = document.querySelectorAll("{CARD_SELECTOR}")[cardDomIndex].getBoundingClientRect();
    const buttons = [...document.querySelectorAll("{CONFIRM_GUESS_SELECTOR}")];
    return 1 + buttons.findIndex(button => {{
        const box = button.getBoundingClientRect();
        const x = box.x + box.width / 2;
        const y = box.y + box.height / 2;
        return card.left <= x && x <= card.right && card.top <= y && y <= card.bottom;
    }});
}}
"""
_COUNT_REVEALED_JS = f"() => ({READ_CARDS_JS.strip()})().filter(card => card.revealed).length"
# The site's persisted tutorial state; disabling the quick guide stops its popups from covering controls.
_DISABLE_QUICK_GUIDE_JS = """
localStorage.setItem(
    "cno-tutorial",
    JSON.stringify({state: {seenSteps: [], quickGuideDisabled: true, manualQuickGuideState: null}, version: 0}),
);
"""
# A given clue shows its word and card amount, while the clue being written still has the input.
_CLUE_SHOWN_JS = f"""
() => {{
    const slot = document.querySelector("{CLUE_SLOT_SELECTOR}");
    if (!slot || slot.querySelector("input")) return false;
    return slot.innerText.split("\\n").filter(line => line.trim()).length >= {MIN_CLUE_LINES};
}}
"""
_CARD_REVEALED_JS = f"revealedCount => ({_COUNT_REVEALED_JS.strip()})() > revealedCount"
_CLUE_CHANGED_JS = f'clueText => document.querySelector("{CLUE_SLOT_SELECTOR}")?.innerText !== clueText'
# A guess was made when a card is revealed; the turn ended (e.g. pass) when the clue text changes.
_GUESS_OR_TURN_END_JS = f"""
([revealedCount, clueText]) => ({_CARD_REVEALED_JS})(revealedCount) || ({_CLUE_CHANGED_JS})(clueText)
"""


class CodenamesGameLanguage(StrEnum):
    ENGLISH = "english"
    HEBREW = "hebrew"


DEFAULT_LANGUAGE = CodenamesGameLanguage.ENGLISH

# Label of each language's button in the "Word packs & language" dialog.
LANGUAGE_LABELS: Mapping[CodenamesGameLanguage, str] = {
    CodenamesGameLanguage.ENGLISH: "ENGLISH",
    CodenamesGameLanguage.HEBREW: "עברית",
}


class IllegalOperation(Exception):  # noqa: N818
    pass


@dataclass
class GameConfigs:
    language: CodenamesGameLanguage = DEFAULT_LANGUAGE


@dataclass(frozen=True)
class TraceOptions:
    """Where and how to record Playwright traces (view them with `playwright show-trace <file>`).

    Traces hold DOM snapshots; `screenshots` also records a screencast, which makes traces much larger.
    """

    dir: Path
    screenshots: bool = False


class _ThreadPlaywright(threading.local):
    """Playwright's sync API is bound to the thread that started it, so keep one instance per thread."""

    def __init__(self) -> None:
        self.playwright: Playwright | None = None
        self.users = 0

    def acquire(self) -> Playwright:
        if self.playwright is None:
            self.playwright = sync_playwright().start()
        self.users += 1
        return self.playwright

    def release(self) -> None:
        self.users -= 1
        if self.users > 0 or self.playwright is None:
            return
        self.playwright.stop()
        self.playwright = None


_PLAYWRIGHT = _ThreadPlaywright()


class CodenamesGamePlayerAdapter:
    """Drives a single player's browser session on codenames.game.

    All calls on an adapter must come from the thread that created it (a Playwright constraint).
    With `trace`, a Playwright trace of the session is saved on close.
    """

    def __init__(
        self,
        player: Player,  # type: ignore[type-arg]
        *,
        headless: bool = True,
        game_url: str | None = None,
        trace: TraceOptions | None = None,
    ) -> None:
        if player.is_human or isinstance(player, Agent):
            headless = False
        self._browser: Browser = _PLAYWRIGHT.acquire().chromium.launch(headless=headless)
        self._context: BrowserContext = self._browser.new_context(viewport={"width": 1280, "height": 900})
        self._trace = trace
        if trace is not None:
            self._context.tracing.start(title=player.name, screenshots=trace.screenshots, snapshots=True, sources=True)
        self._context.add_init_script(_DISABLE_QUICK_GUIDE_JS)
        self.page: Page = self._context.new_page()
        self.page.set_default_timeout(DEFAULT_TIMEOUT_MS)
        self.player = player
        self.game_url = game_url

    # Utils #

    @property
    def log_prefix(self) -> str:
        return wrap(self.player.name)

    def __str__(self) -> str:
        return f"{self.player} adapter"

    # Methods #

    def open(self) -> CodenamesGamePlayerAdapter:
        game_url = self.game_url or WEBAPP_URL
        log.info("%s opening %s", self.log_prefix, game_url)
        self.page.goto(game_url)
        return self

    def host_game(self) -> CodenamesGamePlayerAdapter:
        """Create a new room. Entering a nickname on the landing page creates the room directly."""
        log.info("%s creating a room...", self.log_prefix)
        self.login()
        self.page.wait_for_url(ROOM_URL_GLOB, timeout=ROOM_CREATION_TIMEOUT_MS)
        self.game_url = self.page.url
        log.info("%s New game created", self.log_prefix)
        return self

    def login(self) -> CodenamesGamePlayerAdapter:
        log.info("%s logging in...", self.log_prefix)
        self.page.locator("#nickname").fill(self.player.name)
        self.page.get_by_role("button", name="ENTER GAME").click()
        self.get_join_button().wait_for(timeout=ROOM_CREATION_TIMEOUT_MS)
        return self

    def configure_language(self, language: CodenamesGameLanguage) -> None:
        log.info("%s configuring language to %s", self.log_prefix, language)
        label = LANGUAGE_LABELS.get(language, language.value.upper())
        self.page.locator("button", has_text="WORD PACKS").first.click()
        if not self._try_pick_language(label):
            log.warning("%s language [%s] selection failed", self.log_prefix, language)
        self.page.get_by_role("button", name="CONFIRM SELECTION").click()

    def _try_pick_language(self, label: str) -> bool:
        """Pick from the quick choices, or from the full list behind "ALL LANGUAGES" (a nested dialog)."""
        dialog = self.page.get_by_role("dialog").last
        try:
            # Language buttons have no accessible name (their text is inside nested articles), so match by text.
            dialog.locator("button", has_text=label).first.click(timeout=3000)
        except PlaywrightError:
            log.debug("%s language [%s] not in quick choices", self.log_prefix, label)
        else:
            return True
        try:
            dialog.get_by_role("button", name="ALL LANGUAGES").click()
            self.page.get_by_role("dialog").last.locator("button", has_text=label).first.click()
        except PlaywrightError:
            return False
        return True

    def choose_role(self) -> CodenamesGamePlayerAdapter:
        log.info("%s picking role...", self.log_prefix)
        self.get_join_button().click()
        return self

    def get_game_url(self) -> str:
        if not self.game_url:
            self.game_url = self.page.url
        return self.game_url

    def start_game(self) -> CodenamesGamePlayerAdapter:
        self.page.get_by_role("button", name="START GAME").click()
        return self

    def parse_board(self, language: str) -> ClassicBoard:
        log.debug("Parsing board...")
        self.page.locator(CARD_SELECTOR).nth(BOARD_SIZE - 1).wait_for()
        parsed_cards = self._get_full_board()
        cards = [parsed.card for parsed in parsed_cards]
        log.debug("Board parsed.")
        return ClassicBoard(language=language, cards=cards)

    def transmit_clue(self, clue: Clue) -> CodenamesGamePlayerAdapter:
        log.debug("Sending clue: %s", clue)
        clue_area = self.get_clue_area()
        clue_area.locator("input").fill(clue.word)
        number_trigger = clue_area.locator("button[aria-haspopup='dialog']").first
        number_trigger.click()
        # Other dialogs may be open too; the number popover is the one this button controls.
        number_dialog = self.page.locator(f"[id='{number_trigger.get_attribute('aria-controls')}']")
        number_label = str(clue.card_amount) if clue.card_amount <= MAX_NUMBERED_CLUE else "∞"
        number_dialog.get_by_role("button", name=number_label, exact=True).click()
        number_dialog.wait_for(state="detached")
        clue_area.locator("button").last.click()
        clue_area.locator("input").wait_for(state="detached")
        return self

    def transmit_guess(self, guess: Guess) -> CodenamesGamePlayerAdapter:
        log.debug("Sending guess: %s", guess)
        revealed_count = self._count_revealed()
        clue_area = self.get_clue_area()
        if guess.card_index == PASS_GUESS:
            clue_text = clue_area.inner_text()
            clue_area.locator("button").last.click()
            self.page.wait_for_function(_CLUE_CHANGED_JS, arg=clue_text)
            return self
        dom_index = self._get_full_board()[guess.card_index].dom_index
        self._select_card(dom_index).click()
        self.page.wait_for_function(_CARD_REVEALED_JS, arg=revealed_count)
        return self

    def _select_card(self, dom_index: int) -> Locator:
        """Click a card and return its confirm button.

        A click landing while the board updates after a reveal selects the card without showing the button,
        so click again if it does not show up.
        """
        for attempt in range(1, CARD_SELECT_ATTEMPTS + 1):
            self.page.locator(CARD_SELECTOR).nth(dom_index).click()
            try:
                handle = self.page.wait_for_function(
                    _CONFIRM_BUTTON_OVER_CARD_JS, arg=dom_index, timeout=CONFIRM_APPEAR_TIMEOUT_MS
                )
            except PlaywrightTimeoutError:
                log.debug("%s confirm button did not show (attempt %d)", self.log_prefix, attempt)
                continue
            button_number: int = handle.json_value()
            return self.page.locator(CONFIRM_GUESS_SELECTOR).nth(button_number - 1)
        msg = f"Confirm button did not show for card {dom_index}"
        raise IllegalOperation(msg)

    def close(self) -> None:
        try:
            self._save_trace()
            self._browser.close()
        except PlaywrightError as e:
            log.debug("Failed to close browser: %s", e)
        _PLAYWRIGHT.release()

    def _save_trace(self) -> None:
        if self._trace is None:
            return
        self._trace.dir.mkdir(parents=True, exist_ok=True)
        trace_path = self._trace.dir / sanitize_for_path(f"{self.player.name}.zip")
        self._context.tracing.stop(path=trace_path)
        log.info("%s trace saved to %s", self.log_prefix, trace_path.absolute())

    # Elements #

    def get_join_button(self) -> Locator:
        team = self.player.team.value.lower()
        role = "Spy" if isinstance(self.player, Spymaster) else "Op"
        return self.page.locator(f"[data-match-slot='{team}{role}'] button.joinTeam")

    def get_clue_area(self) -> Locator:
        return self.page.locator(CLUE_SLOT_SELECTOR)

    def _get_full_board(self) -> list[ParsedCard]:
        parsed_cards = parse_cards(self.page)
        if len(parsed_cards) < BOARD_SIZE:
            msg = f"Expected {BOARD_SIZE} cards, loaded {len(parsed_cards)}"
            raise ValueError(msg)
        return parsed_cards

    def _count_revealed(self) -> int:
        count: int = self.page.evaluate(_COUNT_REVEALED_JS)
        return count

    # Other #

    def screenshot(self, tag: str, *, raise_on_error: bool = False) -> str | None:
        return save_screenshot(adapter=self, tag=tag, raise_on_error=raise_on_error)

    def read_clue(self) -> Clue:
        """Read the clue currently shown to players who are not giving it."""
        clue_area = self.get_clue_area()
        if clue_area.locator("input").count() > 0:
            msg = "Clue is still being written"
            raise ValueError(msg)
        lines = [line.strip() for line in clue_area.inner_text().splitlines() if line.strip()]
        if len(lines) < MIN_CLUE_LINES:
            msg = f"No clue shown: {lines}"
            raise ValueError(msg)
        card_amount = lines[-1]
        return Clue(word=lines[0].lower(), card_amount=int(card_amount) if card_amount.isdigit() else BOARD_SIZE)

    def wait_for_clue(self) -> Clue:
        log.debug("Waiting for clue...")
        self.page.wait_for_function(_CLUE_SHOWN_JS, timeout=TURN_TIMEOUT_MS)
        return self.read_clue()

    def detect_visibility_change(self, revealed_card_indexes: set[int]) -> int | None:
        log.debug("Looking for visibility change...")
        board = self.parse_board(language="")
        for i, card in enumerate(board.cards):
            if card.revealed and i not in revealed_card_indexes:
                log.debug("Found a visibility change at index %s", wrap(i))
                return i
        log.debug("No visibility change found")
        return None

    def wait_for_guess(self, game_state: OperativeState) -> Guess:  # type: ignore[type-arg]
        """Wait until a card is revealed (a guess) or the clue changes without one (a pass)."""
        log.debug("Waiting for guess...")
        revealed_card_indexes = set(game_state.board.revealed_card_indexes)
        clue_text = self.get_clue_area().inner_text()
        # If the clue is already gone, the turn ended before we started waiting.
        if self.page.evaluate(_CLUE_SHOWN_JS):
            self.page.wait_for_function(
                _GUESS_OR_TURN_END_JS, arg=[len(revealed_card_indexes), clue_text], timeout=TURN_TIMEOUT_MS
            )
        card_index = self.detect_visibility_change(revealed_card_indexes)
        if card_index is None:
            log.debug("No card revealed, returning pass guess.")
            return Guess(card_index=PASS_GUESS)
        return Guess(card_index=card_index)
