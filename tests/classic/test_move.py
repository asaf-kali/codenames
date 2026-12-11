from codenames.classic.team import ClassicTeam
from codenames.classic.types import ClassicGivenClue
from codenames.generic.move import Clue


def test_clue_to_string() -> None:
    clue = Clue(word="ocean", card_amount=2)
    assert str(clue) == "[ocean] [2]"


def test_clue_with_words_to_string() -> None:
    clue = Clue(word="ocean", card_amount=2, for_words=("wave", "ship"))
    assert str(clue) == "[ocean] [2] for: ('wave', 'ship')"


def test_given_clue_to_string() -> None:
    given_clue = ClassicGivenClue(word="ocean", card_amount=2, team=ClassicTeam.BLUE)
    assert str(given_clue) == "[ocean] [2]"
