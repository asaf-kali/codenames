from codenames.classic.runner import ClassicGamePlayers
from codenames.classic.team import ClassicTeam
from tests.classic.utils.types import ClassicCheaterOperator, ClassicCheaterSpymaster


def build_cheaters() -> ClassicGamePlayers:
    blue_spymaster = ClassicCheaterSpymaster(name="Yoda", team=ClassicTeam.BLUE, card_amount=5)
    red_spymaster = ClassicCheaterSpymaster(name="Einstein", team=ClassicTeam.RED, card_amount=1)
    blue_operative = ClassicCheaterOperator(name="Anakin", team=ClassicTeam.BLUE, spymaster=blue_spymaster)
    red_operative = ClassicCheaterOperator(name="Newton", team=ClassicTeam.RED, spymaster=red_spymaster)
    return ClassicGamePlayers.from_collection(blue_spymaster, blue_operative, red_spymaster, red_operative)
