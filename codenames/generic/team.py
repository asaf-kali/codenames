from __future__ import annotations  # noqa: D100

from enum import StrEnum


class Team(StrEnum):  # noqa: D101
    @property
    def as_card_color(self) -> str:  # noqa: D102
        raise NotImplementedError
