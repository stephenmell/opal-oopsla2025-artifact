from env import *
from syntax import *

import inspect

T = TypeVar("T")
Varifiable : TypeAlias = Union[
    Callable[[Var], T],
    Callable[[Var, Var], T],
    Callable[[Var, Var, Var], T],
    Callable[[Var, Var, Var, Var], T],
    Callable[[Var, Var, Var, Var, Var], T],
    Callable[[Var, Var, Var, Var, Var, Var], T],
    Callable[[Var, Var, Var, Var, Var, Var, Var], T],
    Callable[[Var, Var, Var, Var, Var, Var, Var, Var], T],
    Callable[[Var, Var, Var, Var, Var, Var, Var, Var, Var], T],
    Callable[[Var, Var, Var, Var, Var, Var, Var, Var, Var, Var], T],
    Callable[[Var, Var, Var, Var, Var, Var, Var, Var, Var, Var, Var], T],
]
def varify(f : Varifiable[T]) -> T:
    arg_names = inspect.getargs(f.__code__).args
    args = tuple(var(name) for name in arg_names)
    return f(*args)
