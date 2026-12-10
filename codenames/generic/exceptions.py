class CardNotFoundError(ValueError):  # noqa: D100, D101
    def __init__(self, word: str):  # noqa: ANN204, D107
        self.word = word
        super().__init__(f"Card not found: {self.word}")


class QuitGame(Exception):  # noqa: D101, N818
    pass


class GameRuleError(Exception):  # noqa: D101
    pass


class InvalidTurn(GameRuleError):  # noqa: D101, N818
    pass


class GameIsOver(InvalidTurn):  # noqa: D101
    def __init__(self):  # type: ignore[no-untyped-def]  # noqa: ANN204, D107
        super().__init__("Game is over!")


class InvalidClue(GameRuleError):  # noqa: D101, N818
    pass


class InvalidGuess(GameRuleError):  # noqa: D101, N818
    pass
