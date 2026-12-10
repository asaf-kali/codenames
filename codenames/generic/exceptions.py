class CardNotFoundError(ValueError):
    def __init__(self, word: str):  # noqa: ANN204
        self.word = word
        super().__init__(f"Card not found: {self.word}")


class QuitGame(Exception):  # noqa: N818
    pass


class GameRuleError(Exception):
    pass


class InvalidTurn(GameRuleError):  # noqa: N818
    pass


class GameIsOver(InvalidTurn):
    def __init__(self):  # type: ignore[no-untyped-def]  # noqa: ANN204
        super().__init__("Game is over!")


class InvalidClue(GameRuleError):  # noqa: N818
    pass


class InvalidGuess(GameRuleError):  # noqa: N818
    pass
