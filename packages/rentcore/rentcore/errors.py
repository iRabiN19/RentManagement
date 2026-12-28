"""Error types shared by the API and both apps."""


class RuleViolation(ValueError):
    """A business rule was broken. `code` is stable; `params` hold display values."""

    def __init__(self, code: str, **params: object) -> None:
        self.code = code
        self.params = params
        super().__init__(f"{code}: {params}" if params else code)
