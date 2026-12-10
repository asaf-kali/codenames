from __future__ import annotations  # noqa: D100

import random
from typing import Collection, NamedTuple  # noqa: UP035


class ExtractResult[T](NamedTuple):  # noqa: D101
    remaining: tuple[T, ...]
    sample: tuple[T, ...]


def extract_random_subset[T](elements: Collection[T], subset_size: int) -> ExtractResult[T]:  # noqa: D103
    elements = tuple(elements)
    sample = tuple(random.sample(elements, k=subset_size))
    remaining = tuple(e for e in elements if e not in sample)
    return ExtractResult(remaining=remaining, sample=sample)
