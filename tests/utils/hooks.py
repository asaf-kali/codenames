import copy  # noqa: D100
from dataclasses import dataclass
from typing import Callable, ContextManager  # noqa: UP035
from unittest import mock


@dataclass(frozen=True)
class FunctionCall:  # noqa: D101
    args: tuple  # type: ignore[type-arg]
    kwargs: dict  # type: ignore[type-arg]
    result: object


class FunctionHook:  # noqa: D101
    def __init__(self):  # type: ignore[no-untyped-def]  # noqa: ANN204, D107
        self.calls: list[FunctionCall] = []

    def append(self, call: FunctionCall):  # type: ignore[no-untyped-def]  # noqa: ANN201, D102
        self.calls.append(call)

    @property
    def results(self) -> list:  # type: ignore[type-arg]  # noqa: D102
        return [call.result for call in self.calls]


def hook_calls(func: Callable) -> Callable:  # type: ignore[type-arg]  # noqa: D103
    hook = FunctionHook()  # type: ignore[no-untyped-call]

    def wrapper(*args, **kwargs):  # type: ignore[no-untyped-def]  # noqa: ANN002, ANN003, ANN202
        copy_args, copy_kwargs = copy.deepcopy(args), copy.deepcopy(kwargs)
        result = func(*args, **kwargs)
        call = FunctionCall(copy_args, copy_kwargs, copy.deepcopy(result))
        hook.append(call)
        return result

    wrapper.hook = hook  # type: ignore  # noqa: PGH003
    return wrapper


def hook_method(target: object, method_name: str) -> ContextManager:  # type: ignore[type-arg]  # noqa: D103
    wrapper = hook_calls(getattr(target, method_name))
    mock_method = mock.patch.object(target=target, attribute=method_name, new=wrapper)
    return mock_method  # noqa: RET504
