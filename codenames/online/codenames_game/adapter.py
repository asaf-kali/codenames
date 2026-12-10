from __future__ import annotations  # noqa: D100

import logging
import os
from dataclasses import dataclass
from enum import StrEnum
from time import sleep
from typing import TYPE_CHECKING, Callable, Mapping  # noqa: UP035

from selenium import webdriver
from selenium.common import ElementNotInteractableException
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By

from codenames.classic.board import ClassicBoard
from codenames.generic.move import PASS_GUESS, Clue, Guess
from codenames.generic.player import Player, Spymaster
from codenames.generic.state import OperativeState  # noqa: TC001
from codenames.online.codenames_game.agent import Agent
from codenames.online.codenames_game.card_parser import _parse_card
from codenames.online.codenames_game.screenshot import save_screenshot
from codenames.online.utils import (
    PollingTimeout,
    fill_input,
    multi_click,
    poll_elements,
)
from codenames.utils.formatting import wrap

if TYPE_CHECKING:
    from selenium.webdriver.remote.webelement import WebElement

log = logging.getLogger(__name__)

WEBAPP_URL = "https://codenames.game/"


class CodenamesGameLanguage(StrEnum):  # noqa: D101
    ENGLISH = "english"
    HEBREW = "hebrew"


DEFAULT_LANGUAGE = CodenamesGameLanguage.ENGLISH


class IllegalOperation(Exception):  # noqa: D101, N818
    pass


@dataclass
class GameConfigs:  # noqa: D101
    language: CodenamesGameLanguage = DEFAULT_LANGUAGE


class CodenamesGamePlayerAdapter:  # noqa: D101
    def __init__(  # noqa: ANN204, D107
        self,
        player: Player,  # type: ignore[type-arg]
        implicitly_wait: int = 1,
        headless: bool = True,  # noqa: FBT001, FBT002
        chromedriver_path: str | None = None,
        game_url: str | None = None,
    ):
        options = webdriver.ChromeOptions()
        if player.is_human or isinstance(player, Agent):
            headless = False
        if headless:
            options.add_argument("headless")
        if not chromedriver_path:
            chromedriver_path = os.environ.get("CHROMEDRIVER_PATH")
        service = Service(executable_path=chromedriver_path)
        self.driver = webdriver.Chrome(service=service, options=options)
        self.driver.implicitly_wait(implicitly_wait)
        self.player = player
        self.game_url = game_url

    # Utils #

    @property
    def log_prefix(self) -> str:  # noqa: D102
        return wrap(self.player.name)

    def __str__(self) -> str:  # noqa: D105
        return f"{self.player} adapter"

    # Methods #

    def open(self) -> CodenamesGamePlayerAdapter:  # noqa: D102
        game_url = self.game_url or WEBAPP_URL
        log.info(f"{self.log_prefix} opening {game_url}")  # noqa: G004
        self.driver.get(game_url)
        return self

    def host_game(self) -> CodenamesGamePlayerAdapter:  # noqa: D102
        log.info(f"{self.log_prefix} creating a room...")  # noqa: G004
        create_room_button = self.poll_element(self.get_create_room_button)
        multi_click(create_room_button)
        sleep(1)
        self.login()  # type: ignore[no-untyped-call]
        log.info(f"{self.log_prefix} New game created")  # noqa: G004
        return self

    def try_click_full_settings(self) -> bool:  # noqa: D102
        try:
            full_settings_button = self.poll_element(self.get_full_settings_button, timeout_sec=3)
            full_settings_button.click()
            sleep(0.2)
            return True  # noqa: TRY300
        except PollingTimeout:
            log.info("Full settings button not found, trying without it")
            self.screenshot("no full settings button")
            return False

    def click_language_selector(self) -> bool:  # noqa: D102
        language_selector = self.poll_element(self.get_language_selector)
        language_selector.click()
        sleep(0.2)
        return True

    def try_pick_language(self, language: str) -> bool:  # noqa: D102
        try:

            def get_language_flag() -> WebElement:
                return self.get_language_option(language)

            language_flag = self.poll_element(get_language_flag, timeout_sec=3)
            language_flag.click()
            sleep(0.2)
            return True  # noqa: TRY300
        except (PollingTimeout, ElementNotInteractableException):
            log.info(f"Language [{language}] selection failed")  # noqa: G004
            self.screenshot("language selection failed")
            return False

    def configure_language(self, language: CodenamesGameLanguage):  # type: ignore[no-untyped-def]  # noqa: ANN201, D102
        # if language == DEFAULT_LANGUAGE:
        #     log.debug("Skipping language configuration")
        #     return
        log.info(f"{self.log_prefix} configuring language to {language}")  # noqa: G004
        self.try_click_full_settings()
        language_code = get_language_code(language)
        if self.try_pick_language(language_code):
            return
        for i in range(2):
            log.info(f"Trying to select language {language} (attempt {i + 2})...")  # noqa: G004
            self.click_language_selector()
            self.try_pick_language(language_code)

    def login(self):  # type: ignore[no-untyped-def]  # noqa: ANN201, D102
        log.info(f"{self.log_prefix} logging in...")  # noqa: G004
        # Enter nickname
        nickname_input = self.poll_element(self.get_nickname_input)
        fill_input(nickname_input, value=self.player.name)
        # Submit
        submit_button = self.get_login_submit_button()
        multi_click(submit_button)
        return self

    def choose_role(self) -> CodenamesGamePlayerAdapter:  # noqa: D102
        log.info(f"{self.log_prefix} picking role...")  # noqa: G004
        join_button = self.get_join_button()
        # self.screenshot(f"before-join")
        sleep(0.3)
        multi_click(join_button)
        sleep(0.2)
        self.screenshot("after-join")
        return self

    def get_game_url(self) -> str:  # noqa: D102
        if self.game_url:
            return self.game_url
        players_button = self.poll_element(self.get_players_button)
        players_button.click()
        clip_input = self.poll_element(self.get_clip_input)
        self.game_url = clip_input.get_attribute("value")
        players_button.click()
        return self.game_url  # type: ignore  # noqa: PGH003

    def start_game(self):  # type: ignore[no-untyped-def]  # noqa: ANN201, D102
        possible_start_game_buttons = [self.get_start_game_button, self.get_play_with_button]
        start_game_button = self.poll_elements(possible_start_game_buttons)  # ty: ignore[invalid-argument-type]
        multi_click(start_game_button)
        return self

    def parse_board(self, language: str) -> ClassicBoard:  # noqa: D102
        log.debug("Parsing board...")
        card_containers = self.poll_element(self.get_card_containers)
        parse_results = [_parse_card(card) for card in card_containers]
        parse_results.sort(key=lambda result: result.index)
        cards = [result.card for result in parse_results]
        log.debug("Board parsed.")
        return ClassicBoard(language=language, cards=cards)

    def transmit_clue(self, clue: Clue) -> CodenamesGamePlayerAdapter:  # noqa: D102
        log.debug(f"Sending clue: {clue}")  # noqa: G004
        # Clue value
        clue_input = self.poll_element(self.get_clue_input)
        fill_input(clue_input, clue.word)
        sleep(0.1)
        # Number
        number_selector = self.poll_element(self.get_number_wrapper)
        number_selector.click()
        sleep(0.5)

        def get_number_option() -> WebElement:
            return self.get_number_option(number_selector, clue.card_amount)

        number_to_select = self.poll_element(get_number_option)
        number_to_select.click()
        sleep(0.5)
        # Submit
        submit_button = self.poll_element(self.get_give_clue_button)
        submit_button.click()
        sleep(2)
        return self

    def transmit_guess(self, guess: Guess) -> CodenamesGamePlayerAdapter:  # noqa: D102
        log.debug(f"Sending guess: {guess}")  # noqa: G004
        if guess.card_index == PASS_GUESS:
            end_guessing_button = self.poll_element(self.get_end_guessing_button)
            multi_click(end_guessing_button, times=10, warn=False)
        else:

            def get_card_picker() -> WebElement:
                return self.get_card_picker(guess.card_index)

            picker = self.poll_element(get_card_picker)
            multi_click(picker, times=10, warn=False)
        sleep(1.5)
        return self

    def close(self):  # type: ignore[no-untyped-def]  # noqa: ANN201, D102
        try:  # noqa: SIM105
            self.driver.close()
        except:  # pylint: disable=bare-except  # noqa: E722, PGH004, S110
            pass

    # Elements #

    def get_create_room_button(self) -> WebElement:  # noqa: D102
        return self.driver.find_element(by=By.LINK_TEXT, value="CREATE ROOM")

    def get_play_with_button(self) -> WebElement:  # noqa: D102
        return self.driver.find_element(By.XPATH, value="//button[contains(text(),'Play with')]")

    def get_start_game_button(self) -> WebElement:  # noqa: D102
        return self.driver.find_element(By.XPATH, value="//button[contains(text(),'Start New Game')]")

    def get_login_submit_button(self) -> WebElement:  # noqa: D102
        return self.driver.find_element(by=By.CSS_SELECTOR, value="button[type='submit']")

    def get_nickname_input(self) -> WebElement:  # noqa: D102
        return self.driver.find_element(by=By.ID, value="nickname-input")

    def get_full_settings_button(self) -> WebElement:  # noqa: D102
        return self.driver.find_element(by=By.XPATH, value="//button[contains(text(),'Full Settings')]")

    def get_language_selector(self) -> WebElement:  # noqa: D102
        return self.driver.find_element(by=By.XPATH, value="//*[contains(text(),'Select language of words')]")

    def get_language_option(self, language_code: str) -> WebElement:  # noqa: D102
        return self.driver.find_element(by=By.CLASS_NAME, value=language_code)

    def get_team_window(self) -> WebElement:  # noqa: D102
        team_window_id = f"teamBoard-{self.player.team.value.lower()}"  # noqa: PGH003
        return self.driver.find_element(by=By.ID, value=team_window_id)

    def get_join_button(self) -> WebElement:  # noqa: D102
        team_window = self.poll_element(self.get_team_window)
        role_name = "Spymaster" if isinstance(self.player, Spymaster) else "Operative"
        join_button_text = f"Join as {role_name}"
        return team_window.find_element(by=By.XPATH, value=f".//*[contains(text(),'{join_button_text}')]")

    def get_players_button(self) -> WebElement:  # noqa: D102
        return self.driver.find_element(by=By.XPATH, value="//*[contains(text(),'Players')]")

    def get_clip_input(self) -> WebElement:  # noqa: D102
        return self.driver.find_element(by=By.ID, value="clip-input")

    def get_card_containers(self) -> list[WebElement]:  # noqa: D102
        card_elements = self.driver.find_elements(by=By.CLASS_NAME, value="card")
        card_elements = [element for element in card_elements if element.text != ""]
        if len(card_elements) < 25:  # noqa: PLR2004
            msg = f"Expected 25 cards, loaded {len(card_elements)}"
            raise ValueError(msg)
        return self.driver.find_elements(By.XPATH, value="//div[@role='img']")

    def get_clue_input(self) -> WebElement:  # noqa: D102
        return self.driver.find_element(By.CSS_SELECTOR, value="input[name='clue']")

    def get_number_wrapper(self) -> WebElement:  # noqa: D102
        return self.driver.find_element(By.CLASS_NAME, value="numSelect-wrapper")

    def get_number_option(self, container: WebElement, number: int) -> WebElement:  # noqa: D102
        number_css_selector = f".//div[contains(text(),'{number}')]"
        return container.find_element(By.XPATH, value=number_css_selector)

    def get_give_clue_button(self) -> WebElement:  # noqa: D102
        return self.driver.find_element(by=By.XPATH, value="//button[contains(text(),'Give Clue')]")

    def get_card_picker(self, card_index: int) -> WebElement:  # noqa: D102
        picker_xpath = f"//button[@tabindex='{card_index}']"
        return self.driver.find_element(By.XPATH, value=picker_xpath)

    def get_end_guessing_button(self) -> WebElement:  # noqa: D102
        end_guessing_xpath = "//button[contains(text(),'End Guessing')]"
        return self.driver.find_element(by=By.XPATH, value=end_guessing_xpath)

    def get_clue_text(self) -> WebElement:  # noqa: D102
        xpath = "/html/body/div/div/div/div/div[3]/div/main/div[2]/main/div/article/p[1]"
        return self.driver.find_element(by=By.XPATH, value=xpath)

    def get_cards_text(self) -> WebElement:  # noqa: D102
        xpath = "/html/body/div/div/div/div/div[3]/div/main/div[2]/main/div/article/p[2]"
        return self.driver.find_element(by=By.XPATH, value=xpath)

    # Other #

    def poll_element[T](  # noqa: D102
        self,
        element_getter: Callable[[], T],
        timeout_sec: float = 15,
        poll_interval_sec: float = 0.5,
        screenshot: bool = True,  # noqa: FBT001, FBT002
    ) -> T:
        log.debug(f"Polling [{element_getter.__name__}]...")  # noqa: G004  # ty: ignore[missing-attribute]
        return self.poll_elements(
            element_getters=[element_getter],
            timeout_sec=timeout_sec,
            poll_interval_sec=poll_interval_sec,
            screenshot=screenshot,
        )

    def poll_elements[T](  # noqa: D102
        self,
        element_getters: list[Callable[[], T]],
        timeout_sec: float = 15,
        poll_interval_sec: float = 0.5,
        screenshot: bool = True,  # noqa: FBT001, FBT002
    ) -> T:
        if len(element_getters) > 1:
            log.debug(f"Polling [{len(element_getters)}] elements...")  # noqa: G004
        try:
            return poll_elements(element_getters, timeout_sec=timeout_sec, poll_interval_sec=poll_interval_sec)
        except Exception:
            if screenshot:
                log.info(f"{self.log_prefix} Polling failed, saving screenshot...")  # noqa: G004
                self.screenshot("failed polling")
            raise

    def screenshot(self, tag: str, raise_on_error: bool = False) -> str | None:  # noqa: D102, FBT001, FBT002
        return save_screenshot(adapter=self, tag=tag, raise_on_error=raise_on_error)

    def poll_clue_given(self) -> Clue:  # noqa: D102
        log.debug("Polling for clue given...")
        clue_text = self.poll_element(self.get_clue_text, timeout_sec=180, poll_interval_sec=2)
        cards_text = self.poll_element(self.get_cards_text)
        return Clue(word=clue_text.text.strip(), card_amount=int(cards_text.text[0]))

    def detect_visibility_change(self, revealed_card_indexes: set[int]) -> int | None:  # noqa: D102
        log.debug("Looking for visibility change...")
        board = self.parse_board(language="")
        for i, card in enumerate(board.cards):
            if card.revealed and i not in revealed_card_indexes:
                log.debug(f"Found a visibility change at index {wrap(i)}")  # noqa: G004
                return i
        log.debug("No visibility change found")
        return None

    def has_clue_text(self) -> bool:  # noqa: D102
        try:
            self.poll_element(self.get_clue_text, screenshot=False, timeout_sec=2)
            return True  # noqa: TRY300
        except PollingTimeout:
            return False

    def poll_guess_given(self, game_state: OperativeState) -> Guess:  # type: ignore[type-arg]  # noqa: D102
        log.debug("Polling for guess given...")
        revealed_card_indexes = set(game_state.board.revealed_card_indexes)
        should_return = False
        while not should_return:
            if not self.has_clue_text():
                log.debug("No clue text found, detecting changes last time...")
                should_return = True
            card_index = self.detect_visibility_change(revealed_card_indexes)
            if card_index is not None:
                return Guess(card_index=card_index)
            sleep(1)
        log.debug("Returning pass guess.")
        return Guess(card_index=PASS_GUESS)


LANGUAGE_CODES: Mapping[CodenamesGameLanguage, str] = {
    CodenamesGameLanguage.ENGLISH: "en",
    CodenamesGameLanguage.HEBREW: "he",
}


def get_language_code(language: CodenamesGameLanguage) -> str:  # noqa: D103
    if language in LANGUAGE_CODES:
        return LANGUAGE_CODES[language]
    return language.value[:2]
