import logging
from dataclasses import dataclass

from playwright.sync_api import Locator

from codenames.classic.color import ClassicColor
from codenames.classic.types import ClassicCard

log = logging.getLogger(__name__)


CSS_CLASS_TO_CLASSIC_COLOR = {
    "red": ClassicColor.RED,
    "blue": ClassicColor.BLUE,
    "gray": ClassicColor.NEUTRAL,
    "black": ClassicColor.ASSASSIN,
}


@dataclass
class ParseResult:
    card: ClassicCard
    index: int


def _parse_card(card_container: Locator) -> ParseResult:
    card_element = card_container.locator("div").first
    word = _parse_card_word(card_element=card_element)
    card_color = _parse_card_color(card_element=card_element)
    revealed = _is_card_revealed(card_container=card_container)
    index = _parse_card_index(card_container=card_container)
    card = ClassicCard(word=word, color=card_color, revealed=revealed)
    log.debug(f"Parsed card {index}: {card}")  # noqa: G004
    return ParseResult(card=card, index=index)


def _parse_card_index(card_container: Locator) -> int:
    tabindex = card_container.get_attribute("tabindex")
    if tabindex is None:
        msg = "Card container has no tabindex attribute"
        raise ValueError(msg)
    return int(tabindex)


def _parse_card_word(card_element: Locator) -> str:
    return card_element.inner_text().strip().lower()


def _parse_card_color(card_element: Locator) -> ClassicColor:
    element_classes = (card_element.get_attribute("class") or "").split(" ")
    for css_class, classic_color in CSS_CLASS_TO_CLASSIC_COLOR.items():
        if css_class.lower() in element_classes:
            return classic_color
    msg = f"Could not parse card color from element classes: {element_classes}"
    raise ValueError(msg)


def _is_card_revealed(card_container: Locator) -> bool:
    accessible_name = card_container.get_attribute("aria-label") or card_container.inner_text()
    return "revealed" in accessible_name
