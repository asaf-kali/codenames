from codenames.classic.color import ClassicColor  # noqa: D100
from codenames.classic.team import ClassicTeam
from codenames.classic.types import ClassicCard, ClassicGivenClue


def test_card_to_dict_returns_without_cached_properties():  # type: ignore[no-untyped-def]  # noqa: ANN201, D103
    card = ClassicCard(word="Dog", color=ClassicColor.BLUE, revealed=True)
    assert card.formatted_word == "dog"  # noqa: S101
    card_dict = card.model_dump()
    assert card_dict == {  # noqa: S101
        "word": "Dog",
        "formatted_word": "dog",
        "color": ClassicColor.BLUE,
        "revealed": True,
    }


def test_card_to_dict_returns_with_cached_properties_if_included():  # type: ignore[no-untyped-def]  # noqa: ANN201, D103
    card = ClassicCard(word="Dog", color=ClassicColor.BLUE, revealed=True)
    assert card.formatted_word == "dog"  # noqa: S101
    card_dict = card.model_dump(include={"formatted_word"})
    assert card_dict == {  # noqa: S101
        "formatted_word": "dog",
    }


def test_given_clue_parsing():  # type: ignore[no-untyped-def]  # noqa: ANN201, D103
    data = {"word": "dog", "card_amount": 4, "team": "BLUE"}
    given_clue = ClassicGivenClue.model_validate(data)
    assert given_clue.word == "dog"  # noqa: S101
    assert given_clue.card_amount == 4  # noqa: PLR2004, S101
    assert given_clue.team == ClassicTeam.BLUE  # noqa: S101
