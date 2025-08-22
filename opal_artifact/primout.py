from env import *
from syntax import *

# TODO improve intermediate names by refactoring naming code out of syntax_builder_haxx.py
# e.g. for naming var_prim with something about the python object

def primout(pyobj : Object) -> Body:
    var_prim = var("prim")

    return (
        ("prim", var_prim, pyobj),
    ), (var_prim,)

def primout_false() -> Body:
    var_true = var("true")
    var_false = var("false")
    var_ret = var("ret")
    var_bool_false = var("bool_false")
    call_name = "primout_false"

    return (
        ("def", var_bool_false, ((var_true, var_false,), ((
            ("call", call_name, (var_ret,), var_false, ()),
        ), (var_ret,)))),
    ), (var_bool_false,)

def primout_true() -> Body:
    var_true = var("true")
    var_false = var("false")
    var_ret = var("ret")
    var_bool_true = var("bool_true")
    call_name = "primout_true"

    return (
        ("def", var_bool_true, ((var_true, var_false,), ((
            ("call", call_name, (var_ret,), var_true, ()),
        ), (var_ret,)))),
    ), (var_bool_true,)

def primout_inl(pyobj : Object) -> Body:
    var_inl = var("inl")
    var_inr = var("inr")
    var_prim = var("prim")
    var_ret = var("ret")
    var_sum_inl = var("sum_inl")
    call_name = "primout_inl"

    return (
        ("def", var_sum_inl, ((var_inl, var_inr,), ((
            ("prim", var_prim, pyobj),
            ("call", call_name, (var_ret,), var_inl, (var_prim,)),
        ), (var_ret,)))),
    ), (var_sum_inl,)

def primout_inr(pyobj : Object) -> Body:
    var_inl = var("inl")
    var_inr = var("inr")
    var_prim = var("prim")
    var_ret = var("ret")
    var_sum_inr = var("sum_inr")
    call_name = "primout_inr"

    return (
        ("def", var_sum_inr, ((var_inl, var_inr,), ((
            ("prim", var_prim, pyobj),
            ("call", call_name, (var_ret,), var_inr, (var_prim,)),
        ), (var_ret,)))),
    ), (var_sum_inr,)

def primout_list(pyobjs : Iterable[Object]) -> Body:
    var_init = var("init")
    var_append = var("append")
    statements : List[Statement] = []
    list_cur = var_init

    for i, pyobj in enumerate(pyobjs):
        var_prim = var(f"prim_{i}")
        list_next = var(f"ret_{i}")
        statements.append(
            ("prim", var_prim, pyobj)
        )
        statements.append(
            ("call", f"primout_list_{i}", (list_next,), var_append, (list_cur, var_prim,))
        )
        list_cur = list_next

    var_list = var("list")

    return (
        ("def", var_list, ((var_init, var_append,), (tuple(statements), (list_cur,)))),
    ), (var_list,)

def primout_nat(pyobj : int) -> Body:
    var_init = var("init")
    var_incr = var("incr")
    statements : List[Statement] = []
    nat_cur = var_init

    for i in range(pyobj):
        nat_next = var(f"ret_{i}")
        statements.append(
            ("call", f"primout_nat_{i}", (nat_next,), var_incr, (nat_cur,))
        )
        nat_cur = nat_next

    var_nat = var("nat")

    return (
        ("def", var_nat, ((var_init, var_incr,), (tuple(statements), (nat_cur,)))),
    ), (var_nat,)

from syntax_builder_haxx import VarWrapper, primprog

_Param = ParamSpec("_Param")
_T = TypeVar("_T")
def primout_optional_to_sum(x : Optional[_T]) -> Body:
    if x is None:
        return primout_inl(None)
    else:
        return primout_inr(x)

def wrap_foreign(adaptor : Callable[[_T], Body] = primout) -> Callable[[Callable[_Param, _T]], VarWrapper]:
    def wrap_foreign_1(f : Callable[_Param, _T]) -> VarWrapper:
        def ret(*args : _Param.args, **kwargs : _Param.kwargs) -> Body:
            return adaptor(f(*args, **kwargs))
        ret.__name__ = f.__name__
        return primprog(ret)
    return wrap_foreign_1

def wrap_foreign_async(adaptor : Callable[[_T], Body] = primout) -> Callable[[Callable[_Param, Awaitable[_T]]], VarWrapper]:
    def wrap_foreign_async_1(f : Callable[_Param, Awaitable[_T]]) -> VarWrapper:
        async def ret(*args : _Param.args, **kwargs : _Param.kwargs) -> Body:
            return adaptor(await f(*args, **kwargs))
        ret.__name__ = f.__name__
        return primprog(ret)
    return wrap_foreign_async_1