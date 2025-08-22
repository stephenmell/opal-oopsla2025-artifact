from env import *
from syntax import *
from syntax_builder_haxx import VarWrapper, primprog

def primout(*pyobjs : Object) -> Body:
    component_vars = tuple(var(f"component_{i}") for i, _obj in enumerate(pyobjs))

    return tuple(
        ("prim", component_var, pyobj) for component_var, pyobj in zip(component_vars, pyobjs)
    ), component_vars

def primout_variant(ctor_count : int, ctor_idx : int, args : Body) -> Body:
    ctor_vars = tuple(var(f"case_{i}") for i in range(ctor_count))
    arg_stmts, arg_vars = args
    var_ret = var("ret")
    var_variant = var("variant")
    call_name = f"case_{ctor_idx}"

    return (
        ("def", var_variant, (ctor_vars, ((
            *arg_stmts,
            ("call", call_name, (var_ret,), ctor_vars[ctor_idx], arg_vars),
        ), (var_ret,)))),
    ), (var_variant,)

def adapt_raw(b : Body) -> Body:
    return b

def adapt_none(n : None) -> Body:
    assert n is None
    return primout()

def adapt_prim(pyobj : Object) -> Body:
    return primout(pyobj)

def adapt_prims(pyobjs : IList[Object]) -> Body:
    return primout(*pyobjs)

_Param = ParamSpec("_Param")
_T = TypeVar("_T")
_S = TypeVar("_S")
Adaptor = Callable[[_T], Body]
def adapt_optional_to_sum(inner_adaptor : Adaptor[_T]) -> Adaptor[Optional[_T]]:
    def adaptor(x : Optional[_T]) -> Body:
        if x is None:
            return primout_variant(2, 0, primout())
        else:
            return primout_variant(2, 1, inner_adaptor(x))
    return adaptor

def adapt_bool(b : bool) -> Body:
    if b:
        return primout_variant(2, 1, primout())
    else:
        return primout_variant(2, 0, primout())

def adapt_nat(n : int) -> Body:
    var_s0 = var("s0")
    var_incr = var("incr")
    var_cur = var_s0
    stmts : List[Statement] = []

    for i in range(n):
        var_next = var(f"s{i + 1}")
        stmts.append(("call", f"nat_{i}", (var_next,), var_incr, (var_cur,)))
        var_cur = var_next

    var_nat = var("nat")
    return (
        ("def", var_nat, ((var_s0, var_incr), (tuple(stmts), (var_cur,)))),
    ), (var_nat,)

def adapt_list(inner_adaptor : Adaptor[_T]):
    def inner(l : IList[_T]) -> Body:
        var_s0 = var("s0")
        var_append = var("append")
        var_cur = var_s0
        stmts : List[Statement] = []

        for i, x in enumerate(l):
            var_next = var(f"s{i + 1}")
            x_statements, (x_var,) = inner_adaptor(x)
            stmts.extend(x_statements)
            stmts.append(("call", f"list_{i}", (var_next,), var_append, (var_cur, x_var,)))
            var_cur = var_next

        var_list = var("list")
        return (
            ("def", var_list, ((var_s0, var_append), (tuple(stmts), (var_cur,)))),
        ), (var_list,)

    return inner


def _adapt_list_cons(inner_adaptor : Adaptor[_T], v : _T, k : Object):
    var_s0 = var("s0")
    var_append = var("append")
    var_cur = var_s0
    stmts : List[Statement] = []

    var_next = var(f"sv")
    x_statements, (x_var,) = inner_adaptor(v)
    stmts.extend(x_statements)
    stmts.append(("call", f"list_{v}", (var_next,), var_append, (var_cur, x_var,)))
    var_cur = var_next

    var_next = var(f"sk")
    var_k = var(f"k")
    var_l2 = var(f"l2")
    stmts.append(("prim", var_k, k))
    stmts.append(("call", f"list_k", (var_l2,), var_k, ()))
    stmts.append(("call", f"concat_k", (var_next,), var_l2, (var_cur, var_append,)))
    var_cur = var_next

    var_list = var("list")
    return (
        ("def", var_list, ((var_s0, var_append), (tuple(stmts), (var_cur,)))),
    ), (var_list,)

def _adapt_async_iter(inner_adaptor : Adaptor[_T], l : Thunk[AsyncIterator[_T]]) -> Body:
    async def init() -> Body:
        itr = l()
        async def get_next() -> Body:
            try:
                v = await anext(itr)
                return _adapt_list_cons(inner_adaptor, v, get_next)
            except StopAsyncIteration:
                var_s0 = var("s0")
                var_append = var("append")
                var_list = var("list")
                return (
                    ("def", var_list, ((var_s0, var_append,), ((), (var_s0,)))),
                ), (var_list,)
        return await get_next()

    # var_k = var("k")
    # var_list = var("list")
    # return (
    #     ("prim", var_k, init),
    #     ("call", "list_k", (var_list,), var_k, ()),
    # ), (var_list,)

    var_k = var("k")
    var_s0 = var("s0")
    var_sf = var("sf")
    var_append = var("append")
    var_list = var("list")
    return (
        ("def", var_list, ((var_s0, var_append,), ((
            ("prim", var_k, init),
            ("call", "list_k", (var_list,), var_k, ()),
            ("call", "list", (var_sf,), var_list, (var_s0, var_append)),
        ), (var_sf,)))),
    ), (var_list,)

# def adapt_pair_as_bare(inner_adaptor_a : Adaptor[_T], inner_adaptor_b : Adaptor[_S]) -> Adaptor[Tuple[_T, _S]]:
#     def adaptor(x : Tuple[_T, _S]) -> Body:
#         if x is None:
#             return primout_variant(2, 0, primout())
#         else:
#             return primout_variant(2, 1, inner_adaptor(x))
#     return adaptor

def wrap_foreign(adaptor : Adaptor[_T]) -> Callable[[Callable[_Param, _T]], VarWrapper]:
    def wrap_foreign_1(f : Callable[_Param, _T]) -> VarWrapper:
        def ret(*args : _Param.args, **kwargs : _Param.kwargs) -> Body:
            return adaptor(f(*args, **kwargs))
        ret.__name__ = f.__name__
        return primprog(ret)
    return wrap_foreign_1

def wrap_foreign_async(adaptor : Adaptor[_T]) -> Callable[[Callable[_Param, Awaitable[_T]]], VarWrapper]:
    def wrap_foreign_async_1(f : Callable[_Param, Awaitable[_T]]) -> VarWrapper:
        async def ret(*args : _Param.args, **kwargs : _Param.kwargs) -> Body:
            return adaptor(await f(*args, **kwargs))
        ret.__name__ = f.__name__
        return primprog(ret)
    return wrap_foreign_async_1

_Param = ParamSpec("_Param")
def wrap_foreign_async_iter(adaptor : Adaptor[_T]):
    def wrap_foreign_async_iter_1(f : Callable[_Param, AsyncIterable[_T]]) -> VarWrapper:
        async def ret(*args : _Param.args, **kwargs : _Param.kwargs) -> Body:
            itr = f(*args, **kwargs)
            return _adapt_async_iter(adaptor, async_iter_caching(itr))
        ret.__name__ = f.__name__
        return primprog(ret)
    return wrap_foreign_async_iter_1