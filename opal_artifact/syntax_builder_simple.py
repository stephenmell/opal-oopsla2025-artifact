from env import *
from syntax import *

import inspect

construction_statements_stack : List[List[Statement]] = []


Vars : TypeAlias = Tuple[Var, ...]
FunctionDefinition : TypeAlias = Union[
    Callable[[], Vars],
    Callable[[Var], Vars],
    Callable[[Var, Var], Vars],
    Callable[[Var, Var, Var], Vars],
    Callable[[Var, Var, Var, Var], Vars],
    Callable[[Var, Var, Var, Var, Var], Vars],
    Callable[[Var, Var, Var, Var, Var, Var], Vars],
    Callable[[Var, Var, Var, Var, Var, Var, Var], Vars],
    Callable[[Var, Var, Var, Var, Var, Var, Var, Var], Vars],
    Callable[[Var, Var, Var, Var, Var, Var, Var, Var, Var], Vars],
    Callable[[Var, Var, Var, Var, Var, Var, Var, Var, Var, Var], Vars],
    Callable[[Var, Var, Var, Var, Var, Var, Var, Var, Var, Var, Var], Vars],
]

def prog(pyfunc : FunctionDefinition) -> Thunk[Function]:
    def thunk():
        arg_names = inspect.getargs(pyfunc.__code__).args
        args = tuple(var(name) for name in arg_names)

        construction_statements_stack.append([])
        outputs : Vars = pyfunc(*args) # type: ignore
        statements = tuple(construction_statements_stack.pop())

        return args, (statements, outputs)
    return thunk

def body(pyfunc : Thunk[Vars]) -> Thunk[Body]:
    func = prog(pyfunc)
    return lambda: func()[1]

def include(name : str, thunked_func : Thunk[Function]) -> Var:
    f_var = var(name)

    stmt = "def", f_var, thunked_func()
    construction_statements_stack[-1].append(stmt)
    
    return f_var

def func(pyfunc : FunctionDefinition) -> Var:
    return include(pyfunc.__name__, prog(pyfunc))

def call(out_count : int, call_name : str, f : Var, *args : Var) -> Vars:
    outputs = tuple(var(f"{call_name}.{i}") for i in range(out_count))
    stmt = "call", call_name, outputs, f, args
    construction_statements_stack[-1].append(stmt)
    return outputs

def unpack(out_count : int, p : Var) -> Vars:
    outputs = tuple(var(f"{p.name}.{i}") for i in range(out_count))
    stmt = "unpack", outputs, p
    construction_statements_stack[-1].append(stmt)
    return outputs

def pack(out_name : str, inputs : Vars) -> Var:
    output = var(out_name)
    stmt = "pack", output, inputs
    construction_statements_stack[-1].append(stmt)
    return output

def loop(out_name : str, init : Var, step : Var) -> Var:
    output = var(out_name)
    stmt = "loop", output, init, step
    construction_statements_stack[-1].append(stmt)
    return output


def prim(out_name : str, pyobj : Object) -> Var:
    output = var(out_name)
    stmt = "prim", output, pyobj
    construction_statements_stack[-1].append(stmt)
    return output
