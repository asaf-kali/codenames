from __future__ import annotations  # noqa: D100

from codenames.generic.card import CardColor


class ClassicColor(CardColor):  # noqa: D101
    BLUE = "BLUE"
    RED = "RED"
    NEUTRAL = "NEUTRAL"
    ASSASSIN = "ASSASSIN"

    @property
    def emoji(self) -> str:  # noqa: D102
        return CARD_COLOR_TO_EMOJI[self]


CARD_COLOR_TO_EMOJI = {
    ClassicColor.RED: "🟥",
    ClassicColor.BLUE: "🟦",
    ClassicColor.NEUTRAL: "⬜",
    ClassicColor.ASSASSIN: "💀",
}
