from semantics_common import *

from semantics_cbv_weak import step_func_call, step_prim_call, step_call_with_result, step_unpack, step_loop
# TODO: do we care about var vs unfinished?
ContextItem : TypeAlias = Union[
    Tuple[Literal["unfinished"]],
    Tuple[Literal["var"]],
    Tuple[Literal["func"], Function],
    Tuple[Literal["tuple"], Tuple[Var, ...]],
    Tuple[Literal["prim"], Object],
]
def substitute_var(v : Var, subst : Dict[Var, Var]) -> Var:
    return subst[v] if v in subst else v

def substitute_vars(vars : Tuple[Var, ...], subst : Dict[Var, Var]) -> Tuple[Var, ...]:
    return tuple(substitute_var(v, subst) for v in vars)

def is_value(context : Dict[Var, ContextItem], v : Var) -> bool:
    return context[v] != ("unfinished",)

def all_values(context : Dict[Var, ContextItem], vars : Tuple[Var, ...]) -> bool:
    return all(is_value(context, v) for v in vars)

def step_nli(running_tasks : RunningTasks, term : Function) -> Function:
    inputs, (statements, outputs) = term
    context : Dict[Var, ContextItem] = {}
    for inp in inputs:
        context[inp] = "var",

    subst : Dict[Var, Var] = {}

    new_statements : List[Statement] = []

    for stmt in statements:
        match stmt:
            case "def", f, func:
                new_func = substitute_function(func, subst)
                context[f] = "func", new_func
                new_statements.append(("def", f, new_func))
            case "call", name, outps, f, inps:
                new_inps = substitute_vars(inps, subst)
                new_f = substitute_var(f, subst)
                if is_value(context, new_f):
                    match context[new_f]:
                        case "var",:
                            new_statements.append(("call", name, outps, new_f, new_inps))
                            for outp in outps:
                                context[outp] = "var",
                            is_unfinished = False
                        case "func", func:
                            step_func_call(name, func, new_inps, outps, subst, context, new_statements)
                            is_unfinished = False
                        case "prim", pyobj:
                            if all_values(context, new_inps):
                                step_prim_call(running_tasks, name, pyobj, new_inps, outps, subst, context, new_statements)
                                is_unfinished = False
                            else:
                                is_unfinished = True
                        case _:
                            assert False, f"expected {new_f} to be a function but got {context[new_f]}" # TODO: return error so we can prettyprint
                else:
                    is_unfinished = True
                if is_unfinished:
                    new_statements.append(("call", name, outps, new_f, new_inps))
                    for outp in outps:
                        context[outp] = "unfinished",
            case "pack", outp, inps:
                new_inps = substitute_vars(inps, subst)
                context[outp] = "tuple", new_inps
                new_statements.append(("pack", outp, new_inps))
            case "unpack", outps, inp:
                new_inp = substitute_var(inp, subst)
                if is_value(context, new_inp):
                    match context[new_inp]:
                        case "var",:
                            new_statements.append(("unpack", outps, new_inp))
                            for outp in outps:
                                context[outp] = "var",
                        case "tuple", components:
                            step_unpack(components, outps, subst, context, new_statements)
                        case _:
                            assert False, f"expected {new_inp} to be a tuple but got {context[new_inp]}" # TODO: return error so we can prettyprint
                else:
                    new_statements.append(("unpack", outps, new_inp))
                    for outp in outps:
                        context[outp] = "unfinished",
            case "prim", outp, pyobj:
                new_statements.append(("prim", outp, pyobj))
                context[outp] = "prim", pyobj,
            case "task", name, outps, pyfuture:
                # TODO: you could imagine piling up substitutions here, so now prims can take and return free variables
                if pyfuture.done():
                    step_call_with_result(name, pyfuture.result(), outps, subst, context, new_statements)
                else:
                    new_statements.append(("task", name, outps, pyfuture))
                    for outp in outps:
                        context[outp] = "unfinished",
            case "loop", outp, init, step:
                new_init = substitute_var(init, subst)
                new_step = substitute_var(step, subst)
                if is_value(context, new_step):
                    step_loop(new_init, new_step, outp, subst, context, new_statements)
                else:
                    new_statements.append(("loop", outp, new_init, new_step))
                    context[outp] = "unfinished",
            case x: assert False, x
    new_outps = tuple(substitute_var(outp, subst) for outp in outputs)
    return inputs, (tuple(new_statements), new_outps)

# In order to preserve effects, we only GC unused defs and packs
# However, if there are no effects, everything will ground out at those two
def gc(term : Function) -> Function:
    inputs, (statements, outputs) = term

    needed_vars : MutableSet[Var] = set()
    for outp in outputs:
        needed_vars.add(outp)
    
    new_statements : List[Statement] = []

    for stmt in reversed(statements):
        match stmt:
            case "def", f, func:
                if f in needed_vars:
                    new_statements.insert(0, stmt)
                    fvs : MutableSet[Var] = set()
                    freevars_function(func, fvs)
                    for v in fvs:
                        needed_vars.add(v)
            case "call", _name, _outps, f, inps:
                if True:
                    new_statements.insert(0, stmt)
                    needed_vars.add(f)
                    for inp in inps:
                        needed_vars.add(inp)
            case "pack", outp, inps:
                if outp in needed_vars:
                    new_statements.insert(0, stmt)
                    for inp in inps:
                        needed_vars.add(inp)
            case "unpack", _outps, inp:
                if True:
                    new_statements.insert(0, stmt)
                    needed_vars.add(inp)
            case "prim", outp, _pyobj:
                if outp in needed_vars:
                    new_statements.insert(0, stmt)
            case "task", _name, _outps, _pyfuture:
                if True:
                    new_statements.insert(0, stmt)
            case "loop", outp, init, step:
                if True:
                    new_statements.insert(0, stmt)
                    needed_vars.add(init)
                    needed_vars.add(step)
            case x: assert False, x
    
    return inputs, (tuple(new_statements), outputs)


async def reduce_nli_async(func : Function) -> AsyncIterable[Function]:
    running_tasks : RunningTasks = set()
    cur = func
    while True:
        took_step = False

        res = step_nli(running_tasks, cur)
        if res != cur:
            took_step = True
            cur = res

        res = gc(cur)
        if res != cur:
            took_step = True
            cur = res

        await asyncio.sleep(0)
        if took_step:
            yield res
        else:
            if len(running_tasks) != 0:
                await asyncio.wait(running_tasks, return_when = asyncio.FIRST_COMPLETED)
            else:
                break

def reduce_nli_sync(func : Function) -> Iterable[Function]:
    return async_iter_to_sync(reduce_nli_async(func))