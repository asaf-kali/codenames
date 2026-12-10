import copy  # noqa: D100
from dataclasses import dataclass
from typing import Callable, ContextManager  # noqa: UP035
from unittest import mock


@dataclass(frozen=True)
class FunctionCall:  # noqa: D101
    args: tuple
    kwargs: dict
    result: object


class FunctionHook:  # noqa: D101
    def __init__(self):  # noqa: ANN204, D107
        self.calls: list[FunctionCall] = []

    def append(self, call: FunctionCall):  # noqa: ANN201, D102
        self.calls.append(call)

    @property
    def results(self) -> list:  # noqa: D102
        return [call.result for call in self.calls]


def hook_calls(func: Callable) -> Callable:  # noqa: D103
    hook = FunctionHook()

    def wrapper(*args, **kwargs):  # noqa: ANN002, ANN003, ANN202
        copy_args, copy_kwargs = copy.deepcopy(args), copy.deepcopy(kwargs)
        result = func(*args, **kwargs)
        call = FunctionCall(copy_args, copy_kwargs, copy.deepcopy(result))
        hook.append(call)
        return result

    wrapper.hook = hook  # type: ignore  # noqa: PGH003
    return wrapper


def hook_method(target: object, method_name: str) -> ContextManager:  # noqa: D103
    wrapper = hook_calls(getattr(target, method_name))
    mock_method = mock.patch.object(target=target, attribute=method_name, new=wrapper)
    return mock_method  # noqa: RET504
