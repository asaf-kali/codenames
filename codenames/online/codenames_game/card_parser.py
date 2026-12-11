import logging
from dataclasses import dataclass

from playwright.sync_api import Page
from pydantic import TypeAdapter

from codenames.classic.color import ClassicColor
from codenames.classic.types import ClassicCard

log = logging.getLogger(__name__)


CSS_COLOR_TO_CLASSIC_COLOR = {
    "red": ClassicColor.RED,
    "blue": ClassicColor.BLUE,
    "neutral": ClassicColor.NEUTRAL,
    "black": ClassicColor.ASSASSIN,
}

# Cards are absolutely positioned <article> elements whose inline style sets `--CardColor: var(--<color>-cardBg)`.
# A revealed card is covered by a separate "cover card" <article> (containing `.cover-card-border`) placed at the
# same `translate` position (unused cover cards wait stacked in a deck elsewhere).
# Cards are returned in board order (row by row), with their DOM index for clicking.
READ_CARDS_JS = """
() => {
  const translateOf = (e) => ((e.getAttribute('style') || '').match(/translate:\\s*([^;]+)/) || [])[1] || '';
  const covers = new Set(
    [...document.querySelectorAll('article')]
      .filter((a) => a.querySelector('.cover-card-border'))
      .map(translateOf)
  );
  const cards = [...document.querySelectorAll('article')].filter(
    (a) => (a.getAttribute('style') || '').includes('--CardColor')
  );
  return cards
    .map((a, domIndex) => {
      const translate = translateOf(a);
      const [x, y] = translate.split(' ').map(parseFloat);
      const lines = a.innerText.split('\\n').map((line) => line.trim()).filter(Boolean);
      const color = ((a.getAttribute('style') || '').match(/--CardColor:\\s*var\\(--([a-z]+)-cardBg\\)/) || [])[1];
      return {
        dom_index: domIndex,
        x,
        y,
        word: lines[lines.length - 1] || '',
        color: color || null,
        revealed: covers.has(translate),
      };
    })
    .sort((a, b) => a.y - b.y || a.x - b.x);
}
"""


@dataclass(frozen=True)
class RawCard:
    """A card as read from the page by `READ_CARDS_JS`."""

    dom_index: int
    x: float
    y: float
    word: str
    color: str | None
    revealed: bool


_RAW_CARDS = TypeAdapter(list[RawCard])


@dataclass(frozen=True)
class ParsedCard:
    card: ClassicCard
    dom_index: int


def parse_cards(page: Page) -> list[ParsedCard]:
    raw_cards = _RAW_CARDS.validate_python(page.evaluate(READ_CARDS_JS))
    parsed = [_parse_card(raw) for raw in raw_cards]
    log.debug("Parsed %d cards", len(parsed))
    return parsed


def _parse_card(raw: RawCard) -> ParsedCard:
    color = _parse_card_color(raw.color)
    card = ClassicCard(word=raw.word.lower(), color=color, revealed=raw.revealed)
    return ParsedCard(card=card, dom_index=raw.dom_index)


def _parse_card_color(css_color: str | None) -> ClassicColor:
    if css_color in CSS_COLOR_TO_CLASSIC_COLOR:
        return CSS_COLOR_TO_CLASSIC_COLOR[css_color]
    msg = f"Could not parse card color: {css_color}"
    raise ValueError(msg)
