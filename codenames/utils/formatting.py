from re import finditer  # noqa: D100


def wrap(obj: object) -> str:  # noqa: D103
    return f"[{obj}]"


def camel_case_split(string: str) -> list[str]:  # noqa: D103
    matches = finditer(".+?(?:(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])|$)", string)
    return [m.group(0) for m in matches]
