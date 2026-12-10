from codenames.duet.card import DuetColor  # noqa: D100
from codenames.duet.team import DuetTeam
from codenames.generic.card import Card
from codenames.generic.move import GivenClue, GivenGuess

DuetCard = Card[DuetColor]
DuetCards = tuple[DuetCard, ...]
DuetGivenClue = GivenClue[DuetTeam]
DuetGivenGuess = GivenGuess[DuetColor, DuetTeam]
