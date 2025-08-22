from semantics_common import *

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

def step_sequential_weak(running_tasks : RunningTasks, term : Function) -> Function:
    inputs, (statements, outputs) = term
    # pass over statements one at a time
    # as we pass each, add the new variable(s) to a context which tracks whether they're a value
    # (lambda or pack of values or unpack of value or prim OR STUCK LOOP?) and if so what their value is
    # when we hit a call, if all arguments are values, we copy, marking outputs as non-values (in strong cbv they would be values)
    context : Dict[Var, ContextItem] = {}
    for inp in inputs:
        context[inp] = "var",

    subst : Dict[Var, Var] = {}

    new_statements : List[Statement] = []

    do_eval_stmt = True

    for stmt in statements:
        match stmt:
            case "def", f, func:
                new_func = substitute_function(func, subst)
                context[f] = "func", new_func
                new_statements.append(("def", f, new_func))
            case "call", name, outps, f, inps:
                new_inps = substitute_vars(inps, subst)
                new_f = substitute_var(f, subst)
                if do_eval_stmt and is_value(context, new_f) and all_values(context, new_inps):
                    match context[new_f]:
                        case "var",:
                            new_statements.append(("call", name, outps, new_f, new_inps))
                            for outp in outps:
                                context[outp] = "var",
                        case "func", func:
                            step_func_call(name, func, new_inps, outps, subst, context, new_statements)
                        case "prim", pyobj:
                            step_prim_call(running_tasks, name, pyobj, new_inps, outps, subst, context, new_statements)
                        case _:
                            assert False, f"expected {new_f} to be a function but got {context[new_f]}" # TODO: return error so we can prettyprint
                else:
                    new_statements.append(("call", name, outps, new_f, new_inps))
                    for outp in outps:
                        context[outp] = "unfinished",
                do_eval_stmt = False
            case "pack", outp, inps:
                # probably want to eagarly eliminate pack/unpack pairs
                new_inps = substitute_vars(inps, subst)
                if all_values(context, new_inps):
                    context[outp] = "tuple", new_inps
                else:
                    context[outp] = "unfinished",
                new_statements.append(("pack", outp, new_inps))
            case "unpack", outps, inp:
                new_inp = substitute_var(inp, subst)
                if do_eval_stmt and is_value(context, new_inp):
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
                do_eval_stmt = False
            case "prim", outp, pyobj:
                new_statements.append(("prim", outp, pyobj))
                context[outp] = "prim", pyobj,
            case "task", name, outps, pyfuture:
                # TODO: you could imagine piling up substitutions here, so now prims can take and return free variables
                if do_eval_stmt and pyfuture.done():
                    step_call_with_result(name, pyfuture.result(), outps, subst, context, new_statements)
                else:
                    new_statements.append(("task", name, outps, pyfuture))
                    for outp in outps:
                        context[outp] = "unfinished",
                do_eval_stmt = False
            case "loop", outp, init, step:
                new_init = substitute_var(init, subst)
                new_step = substitute_var(step, subst)
                if do_eval_stmt and is_value(context, new_init) and is_value(context, new_step):
                    step_loop(new_init, new_step, outp, subst, context, new_statements)
                else:
                    new_statements.append(("loop", outp, new_init, new_step))
                    context[outp] = "unfinished",
                do_eval_stmt = False
            case x: assert False, x
    new_outps = tuple(substitute_var(outp, subst) for outp in outputs)
    return inputs, (tuple(new_statements), new_outps)

def step_func_call(
    call_name : str,
    func : Function,
    inps : Tuple[Var, ...],
    outps : Tuple[Var, ...],
    mut_subst : Dict[Var, Var],
    mut_context : Dict[Var, ContextItem], 
    mut_statements : List[Statement],
):
    func_subst = dict(mut_subst)
    assert len(inps) == len(func[0]), f"call \"{call_name}\": expected {len(func[0])} arguments ({tuple(v.name for v in func[0])}) but got {len(inps)} (({tuple(inp.name for inp in inps)}))"
    for param, inp in zip(func[0], inps):
        func_subst[param] = inp
    fresh_body = copy_body(func[1], func_subst, call_name)
    mut_statements.extend(fresh_body[0])
    assert len(outps) == len(fresh_body[1]), f"call \"{call_name}\": expected {len(outps)} return values ({tuple(outp.name for outp in outps)}) but got {len(fresh_body[1])} ({tuple(v.name for v in fresh_body[1])})"
    for outp, result in zip(outps, fresh_body[1]):
        mut_subst[outp] = result
        mut_context[result] = "unfinished",

def step_unpack(
    components : Tuple[Var, ...],
    outps : Tuple[Var, ...],
    mut_subst : Dict[Var, Var],
    mut_context : Dict[Var, ContextItem], 
    mut_statements : List[Statement],
):
    assert len(outps) == len(components), f"unpack: expected {len(outps)} outputs ({(outp.name for outp in outps)}) but got {len(components)} ({(comp.name for comp in components)})"
    for outp, comp in zip(outps, components):
        mut_subst[outp] = comp
        mut_context[outp] = "unfinished",

def step_call_with_result(
    call_name : str,
    new_body : Body,
    outps : Tuple[Var, ...],
    mut_subst : Dict[Var, Var],
    mut_context : Dict[Var, ContextItem], 
    mut_statements : List[Statement],
):
    mut_statements.extend(new_body[0])
    assert len(outps) == len(new_body[1]), f"call \"{call_name}\": expected {len(outps)} return values ({tuple(outp.name for outp in outps)}) but got {len(new_body[1])} ({tuple(v.name for v in new_body[1])})"
    for outp, result in zip(outps, new_body[1]):
        mut_subst[outp] = result
        mut_context[result] = "unfinished",

def step_prim_call(
    running_tasks : RunningTasks,
    call_name : str,
    func : Object,
    inps : Tuple[Var, ...],
    outps : Tuple[Var, ...],
    mut_subst : Dict[Var, Var],
    mut_context : Dict[Var, ContextItem], 
    mut_statements : List[Statement],
):
    inps_prim : List[Object] = []
    for inp in inps:
        match mut_context[inp]:
            case "prim", pyobj:
                inps_prim.append(pyobj)
            case _:
                assert False, f"call \"{call_name}\": expected {inp} to be a prim but got {mut_context[inp]}" # TODO: return error so we can prettyprint
    
    prim_res : Union[Body, Coroutine[Body, typing.Any, typing.Any]] = cast(func)(*inps_prim)
    if asyncio.iscoroutine(prim_res):
        task = asyncio.create_task(prim_res)
        running_tasks.add(task)
        task.add_done_callback(running_tasks.discard)

        mut_statements.append(("task", call_name, outps, task))
        for outp in outps:
            mut_context[outp] = "unfinished",
    else:
        step_call_with_result(call_name, cast(prim_res), outps, mut_subst, mut_context, mut_statements)

def step_loop(
    init : Var,
    step : Var,
    outp : Var,
    mut_subst : Dict[Var, Var],
    mut_context : Dict[Var, ContextItem], 
    mut_statements : List[Statement],
):
    from syntax_builder_simple import prog, loop, Vars
    # mut_statements.append(("loop", outp, new_init, new_step))
    step_out = var(f"{outp.name}_res")
    mut_statements.append(("call", step.name, (step_out,), step, (init,)))

    step_out_case_cont = var(f"{outp.name}_case_cont")
    @prog
    def case_cont_func(next_state : Var) -> Vars:
        ret = loop(outp.name, next_state, step)
        return ret,
    mut_statements.append(("def", step_out_case_cont, case_cont_func()))

    step_out_case_done = var(f"{outp.name}_case_done")
    @prog
    def case_done_func(ret : Var) -> Vars:
        return ret,
    mut_statements.append(("def", step_out_case_done, case_done_func()))

    # TODO: maybe it would be cleaner if we actually did the substitution here, rather than taking another step?
    mut_statements.append(("call", step_out.name, (outp,), step_out, (step_out_case_cont, step_out_case_done,)))

    # the "failure" vars should be invisible to the rest of the semantics for this step
    # TODO: so we should be able to delete these, but the hope was to make it more transparent if something goes wrong
    mut_context[step_out] = "failure", # type: ignore
    mut_context[step_out_case_cont] = "failure", # type: ignore
    mut_context[step_out_case_done] = "failure", # type: ignore

    mut_context[outp] = "unfinished",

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
            case "call", _name, outps, f, inps:
                # if any(outp in needed_vars for outp in outps):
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
            case "unpack", outps, inp:
                if True:
                # if any(outp in needed_vars for outp in outps):
                    new_statements.insert(0, stmt)
                    needed_vars.add(inp)
            case "prim", outp, _pyobj:
                if outp in needed_vars:
                    new_statements.insert(0, stmt)
            case "task", _name, outps, _pyfuture:
                if True:
                # if any(outp in needed_vars for outp in outps):
                    new_statements.insert(0, stmt)
            case "loop", outp, init, step:
                if True:
                # if outp in needed_vars:
                    new_statements.insert(0, stmt)
                    needed_vars.add(init)
                    needed_vars.add(step)
            case x: assert False, x
    
    return inputs, (tuple(new_statements), outputs)

async def reduce_sequential_async(func : Function) -> AsyncIterable[Function]:
    running_tasks : RunningTasks = set()
    cur = func
    while True:
        took_step = False

        res = step_sequential_weak(running_tasks, cur)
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

def reduce_sequential_sync(func : Function) -> Iterable[Function]:
    return async_iter_to_sync(reduce_sequential_async(func))
