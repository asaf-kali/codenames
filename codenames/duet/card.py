from __future__ import annotations  # noqa: D100

from codenames.generic.card import CardColor


class DuetColor(CardColor):  # noqa: D101
    GREEN = "GREEN"
    NEUTRAL = "NEUTRAL"
    ASSASSIN = "ASSASSIN"
    IRRELEVANT = "IRRELEVANT"

    @property
    def emoji(self) -> str:  # noqa: D102
        return CARD_COLOR_TO_EMOJI[self]


CARD_COLOR_TO_EMOJI = {
    DuetColor.GREEN: "🟩",
    DuetColor.NEUTRAL: "⬜",
    DuetColor.ASSASSIN: "💀",
    DuetColor.IRRELEVANT: "✔️",
}
