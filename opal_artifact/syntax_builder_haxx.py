######## Overview of Syntax Haxx
# This is intended to allow users to write NLI functions in a manner that's as similar to Python as possible
# In particular, it provides decorators (starting with @prog) that can be applied to Python functions
# @prog will then execute the Python function with symbols (Wrappers), which are used to build up an NLI
# term from the operations.
# 
# There are two main aspects of complexity:
# - Connecting statmenets inside of a @prog-annotated function to that prog call, via `global_construction_stack`
# - Extracting the number and names of the left-hand side of assignments, via repeated execution and source-code inspection
# 
### Global Context
# Every time @prog/@func/etc (_make_body) is called, it pushes a new frame to `global_construction_stack`
# Then when user-facing functions (e.g. pack(), unpack(), func(), or __call__ on Wrappers) are called, they
# can peek at `global_construction_stack[-1]` to find the context of the nearest enclosing @prog/etc. This stack
# should not be used otherwise, and non-user-facing functions should explicitly pass things (probably the frame) around.
#
### Extracting LHS Asignee Counts - High-Level
# For something like `a, b = foo()`, foo has no way of knowing that there are two asignees ("a" and "b"), but we want
# to know, since NLI includes LHS variables in statements (particularly "call" and "unpack"), and we'd like to not
# ask the user how many in a redundant way (since they have specified, we just can't get at it).
#
# In order to find out, we'll guess, and if we're wrong, we'll reexecute the function with a new guess (this is in `_make_body()`).
# The third component of a stack frame is a List[int], which ultimately should be the arity of all unpacking assignments
# (e.g. "a, b = ..." and "a, = ...", but not "a = ...") in the function body. We begin executing with this as []. If
# execution completes without issue, we were correct. If there is an unpack, `SuspendWrapper.__iter__` will raise
# `UnwrapStackEmptyException`, which will be caught by `_make_body()`. It will then append a zero, and we'll reexecute.
# Likely it will not be an empty unpack (I actually think this is illegal?), so we'll return an empty tuple, and then
# Python will complain with a `ValueError` that the unpack expected a different number of items. We'll parse the text of
# this error in `unpack_error_num_expected` update the 0 to be the correct number of items, and continue.
#
### Extracting LHS Asignee Counts - Implementation with SuspendedWrapper
# Because we can't actually make a statement until we know its variable asignees, we __call__() and unpack() to return
# something that implements __iter__(), and when that's called is when we can make the statement, we introduce
# SuspendedWrappers, which serve this role. They are a "suspended" call or unpack operation. The operation actually
# happens when their "resolve" method is called. One way this can happen is by __iter__(). However, it is cleaner to
# allow "singletons" (tuples with one element) to be used bare rather than having to be destructured. More than just
# avoiding having trailing commas, this allows us to have anonymous linear uses, e.g. g(f(x)) rather than w = f(x); g(w).
# As such, there is also an `as_singleton` method, which is as if it was unpacked as a single item.
# 
# So that we can intercept __call__ on variables, we use VarWrappers. But because we want to be able to use SuspendedWrappers
# in the same contexts as VarWrappers, we define Wrapper to be either of them. Then, functions which morally expect
# Vars take Wrappers, and then they call `as_singleton` on any SuspendedWrapper they receive, which will cause the suspend
# operation to be materialized, with assumption that it was never destructured because there was nothing interesting to
# destructure.
#
### Extracting LHS Asignee Names
# Finally, while we can now build terms, it is good for debugging to have access to the names on the LHS. To do this, we
# simply inspect the call stack where the call occurred, and we do some simple parsing for whether it's an assignment
# (`parse_output_names``). If so, we parse the LHS of "=" for "," separated items, and we use those as names. Note that
# this can easily fail: return g(f(x)) will fail to parse names, because there are none. In that case, we fall back to
# a reasonable default.

from env import *

from syntax import *
import inspect
import re
import graph_tools

Vars : TypeAlias = Tuple[Var, ...]

def parse_output_names(stack_offset : int) -> Optional[Tuple[str, Tuple[str, ...]]]:
    caller = inspect.getframeinfo(inspect.stack()[2 + stack_offset][0])
    if caller.code_context is None:
        return None
    
    # TODO: we could parse more to capture decorator use
    line = caller.code_context[0]
    eq_parts : List[str] = line.strip().split("=")

    if len(eq_parts) < 2:
        return None
    
    func_name : str = eq_parts[1].split("(")[0].strip()
    rets : Tuple[str, ...] = tuple(a_strip for a in eq_parts[0].split(",") for a_strip in (a.strip(),) if a_strip != "")

    return func_name, rets

def get_call_site_str(stack_offset : int) -> str:
    caller = inspect.getframeinfo(inspect.stack()[2 + stack_offset][0])
    caller_filename_basename = caller.filename.split("/")[-1]
    if caller_filename_basename.endswith(".py"):
        caller_filename_display = caller_filename_basename[:-3]
    else:
        caller_filename_display = caller_filename_basename
    return f"{caller_filename_display}:{caller.lineno}"

ConstructionStackFrame = Tuple[
    List[Statement],
    Dict[int, "SuspendedWrapper"],
    List[int],
]

_toplevel_prims : Dict[Var, Object] = {}
_toplevel_progs : Dict[Var, Function] = {}
_toplevel_prog_deps : Dict[Var, FrozenSet[Var]] = {}

global_construction_stack : List[ConstructionStackFrame] = []

@dataclass(frozen = True)
class UnwrapStackEmptyException(Exception): ...

Operation : TypeAlias = Union[
    Tuple[Literal["call"], str, Var, Tuple[Var, ...]],
    Tuple[Literal["unpack"], Var],
]

Wrapper : TypeAlias = Union["VarWrapper", "SuspendedWrapper"]
WrappersOrWrapper : TypeAlias = Union[Wrapper, Tuple[Wrapper, ...]]
VarWrappers : TypeAlias = Tuple["VarWrapper", ...]

BodyDefinition : TypeAlias = Callable[[], WrappersOrWrapper]
FunctionDefinition : TypeAlias = Union[
    Callable[[], WrappersOrWrapper],
    Callable[[Wrapper], WrappersOrWrapper],
    Callable[[Wrapper, Wrapper], WrappersOrWrapper],
    Callable[[Wrapper, Wrapper, Wrapper], WrappersOrWrapper],
    Callable[[Wrapper, Wrapper, Wrapper, Wrapper], WrappersOrWrapper],
    Callable[[Wrapper, Wrapper, Wrapper, Wrapper, Wrapper], WrappersOrWrapper],
    Callable[[Wrapper, Wrapper, Wrapper, Wrapper, Wrapper, Wrapper], WrappersOrWrapper],
    Callable[[Wrapper, Wrapper, Wrapper, Wrapper, Wrapper, Wrapper, Wrapper], WrappersOrWrapper],
    Callable[[Wrapper, Wrapper, Wrapper, Wrapper, Wrapper, Wrapper, Wrapper, Wrapper], WrappersOrWrapper],
    Callable[[Wrapper, Wrapper, Wrapper, Wrapper, Wrapper, Wrapper, Wrapper, Wrapper, Wrapper], WrappersOrWrapper],
    Callable[[Wrapper, Wrapper, Wrapper, Wrapper, Wrapper, Wrapper, Wrapper, Wrapper, Wrapper, Wrapper], WrappersOrWrapper],
    Callable[[Wrapper, Wrapper, Wrapper, Wrapper, Wrapper, Wrapper, Wrapper, Wrapper, Wrapper, Wrapper, Wrapper], WrappersOrWrapper],
]

W : TypeAlias = Wrapper
Ws : TypeAlias = WrappersOrWrapper

@dataclass
class SuspendedWrapper:
    operation : Operation
    stack_frame : ConstructionStackFrame
    assignment_name : Optional[str]
    resolution : Optional[Tuple["VarWrapper", ...]] = None

    def __post_init__(self):
        self.stack_frame[1][id(self)] = self

    def resolve(self, names : Tuple[str, ...]):
        assert self.resolution is None
        del self.stack_frame[1][id(self)]

        match self.operation:
            case "call", call_str, f, args:
                outputs = _make_call(self.stack_frame, call_str, f, args, names)
            case "unpack", p:
                outputs = _make_unpack(self.stack_frame, p, names)
            case x: assert False, x
        self.resolution = tuple(VarWrapper(v) for v in outputs)

    def singleton_name(self) -> str:
        if self.assignment_name is not None:
            return self.assignment_name
        else:
            match self.operation:
                case "call", _call_str, f, args:
                    return f"{f.name}({','.join(arg.name for arg in args)})"
                case "unpack", p:
                    return f"unpack {p.name}"
                case x: assert False, x
                
    def as_singleton(self) -> "VarWrapper":
        # if global_construction_stack[-1] is not self.stack_frame:
        #     print(f"WARN: suspended wrapper for {self.singleton_name()} singletonized in foreign scope")
        if self.resolution is None:
            self.resolve((self.singleton_name(),))
        assert self.resolution is not None
        ret, = self.resolution
        return ret

    def __iter__(self) -> Iterator["VarWrapper"]:
        assert global_construction_stack[-1] is self.stack_frame, f"suspended wrapper for {self.singleton_name()} unwrapped in wrong scope"
        if not self.stack_frame[2]:
            raise UnwrapStackEmptyException()
        num_outputs = self.stack_frame[2].pop(0)

        names = None
        match parse_output_names(0):
            case _parsed_func, parsed_rets:
                if len(parsed_rets) == num_outputs:
                    # TODO also check correct function call
                    names = parsed_rets
            case _: pass
        if names is None:
            singleton_name = self.singleton_name()
            names = tuple(f"{singleton_name}.{i}" for i in range(num_outputs)) 

        self.resolve(names)
        assert self.resolution is not None
        return iter(self.resolution)

    def __call__(self, *args : Wrapper) -> "SuspendedWrapper":
        return self.as_singleton()(*args)

@dataclass(frozen = True)
class VarWrapper:
    var : Var

    def __call__(self, *args : Wrapper) -> "SuspendedWrapper":
        stack_frame = global_construction_stack[-1]
        arg_vars = tuple(_resolve_wrapper(w).var for w in args)

        match parse_output_names(0):
            case _parsed_func, (singleton,): assignment_name = singleton
            case _: assignment_name = None
        call_str = get_call_site_str(0)

        return SuspendedWrapper(("call", call_str, self.var, arg_vars), stack_frame, assignment_name)

def _resolve_wrapper(w : Wrapper) -> VarWrapper:
    if isinstance(w, SuspendedWrapper):
        return w.as_singleton()
    else:
        return w

def pack(*comps : Wrapper) -> VarWrapper:
    stack_frame = global_construction_stack[-1]
    comp_vars = tuple(_resolve_wrapper(w).var for w in comps)

    match parse_output_names(0):
        case _parsed_func, (singleton,): name = singleton
        case _: name = f"pack({','.join(comp.name for comp in comp_vars)})"
    
    p_var = _make_pack(stack_frame, comp_vars, name)
    return VarWrapper(p_var)

def unpack(p : Wrapper) -> SuspendedWrapper:
    stack_frame = global_construction_stack[-1]
    p_var = _resolve_wrapper(p).var

    match parse_output_names(0):
        case _parsed_func, (singleton,): assignment_name = singleton
        case _: assignment_name = None
    
    return SuspendedWrapper(("unpack", p_var), stack_frame, assignment_name)

def prim(pyobj : Object) -> VarWrapper:
    stack_frame = global_construction_stack[-1]
    match parse_output_names(0):
        case _parsed_func, (singleton,):
            name = singleton
        case _:
            if hasattr(pyobj, "__name__"):
                name = pyobj.__name__
            else:
                name = f"{type(pyobj).__name__}@{hex(id(pyobj))}"

    out_var = _make_prim(stack_frame, pyobj, name)
    return VarWrapper(out_var)

# def loop(init : Wrapper, step : Wrapper) -> VarWrapper:
#     stack_frame = global_construction_stack[-1]
#     init_var = _resolve_wrapper(init).var
#     step_var = _resolve_wrapper(step).var
# 
#     match parse_output_names(0):
#         case _parsed_func, (singleton,): name = singleton
#         case _: name = f"loop({init_var.name},{step_var.name})"
# 
#     out_var = _make_loop(stack_frame, init_var, step_var, name)
#     return VarWrapper(out_var)

def func(pyfunc : FunctionDefinition) -> VarWrapper:
    stack_frame = global_construction_stack[-1]
    func = _make_func(pyfunc)
    v = _make_def(stack_frame, func, pyfunc.__name__)
    return VarWrapper(v)

def body(pyfunc : BodyDefinition) -> Body:
    return _make_body(pyfunc, ())

def prog(pyfunc : FunctionDefinition) -> VarWrapper:
    func = _make_func(pyfunc)
    v = var(pyfunc.__name__)

    freevars : MutableSet[Var] = set()
    freevars_function(func, freevars)
    for fv in freevars:
        assert fv in _toplevel_progs or fv in _toplevel_prims, f"{v.name}: {fv.name}"

    _toplevel_progs[v] = func
    _toplevel_prog_deps[v] = frozenset(freevars)

    return VarWrapper(v)

def primprog(pyobj : Object) -> VarWrapper:
    match parse_output_names(0):
        case _parsed_func, (singleton,):
            name = singleton
        case _:
            if hasattr(pyobj, "__name__"):
                name = pyobj.__name__
            else:
                name = f"{type(pyobj).__name__}@{hex(id(pyobj))}"

    v = var(name)

    _toplevel_prims[v] = pyobj

    return VarWrapper(v)

def isolate_prog(w : VarWrapper) -> Function:
    v = w.var
    inputs, (statements, outputs) = _toplevel_progs[v]

    new_statements : List[Statement] = list(statements)
    encountered_vars : MutableSet[Var] = set()

    edges : List[Tuple[Var, Var]] = []
    def traverse_deps(v2 : Var):
        if v2 in _toplevel_prog_deps:
            for dep in _toplevel_prog_deps[v2]:
                if dep in encountered_vars:
                    continue
                encountered_vars.add(dep)
                edges.append((dep, v2))
                traverse_deps(dep)
    traverse_deps(v)

    prog_deps = list(reversed(
        graph_tools.topological_sort(
            graph_tools.make_graph_from_edges(edges)
        )
    ))
    if prog_deps and prog_deps[0] == v:
        prog_deps.pop(0)
        # print("Warn: isolate_prog issue")
    for v2 in prog_deps:
        if v2 in _toplevel_progs:
            stmt = "def", v2, _toplevel_progs[v2]
            new_statements.insert(0, stmt)
        elif v2 in _toplevel_prims:
            stmt = "prim", v2, _toplevel_prims[v2]
            new_statements.insert(0, stmt)
        else:
            assert False, v2

    return inputs, (tuple(new_statements), outputs)

UNPACK_TOO_MANY_PREFIX = "too many values to unpack (expected "
UNPACK_TOO_FEW_PREFIX = "not enough values to unpack (expected "
def unpack_error_num_expected(e : ValueError) -> int:
    e_msg : str
    e_msg, = e.args
    assert e_msg.startswith(UNPACK_TOO_MANY_PREFIX) or e_msg.startswith(UNPACK_TOO_FEW_PREFIX)
    ret_str = re.search(r'\d+', e_msg).group() # type: ignore
    return int(ret_str)

def _make_func(pyfunc : FunctionDefinition) -> Function:
    arg_names = inspect.getargs(pyfunc.__code__).args
    args = tuple(var(name) for name in arg_names)
    body = _make_body(pyfunc, args)
    return args, body

def _make_body(pyfunc : FunctionDefinition, args : Vars) -> Body:
    arg_wrappers = tuple(VarWrapper(arg) for arg in args)

    next_unwrap_stack : List[int] = []
    while True:
        statements : List[Statement] = []
        suspended_wrappers : Dict[int, SuspendedWrapper] = {}
        unwrap_stack = list(next_unwrap_stack)
        stack_frame : ConstructionStackFrame = (statements, suspended_wrappers, unwrap_stack)

        global_construction_stack.append(stack_frame)
        output_wrappers_or_wrapper : Optional[WrappersOrWrapper] = None
        try:
            output_wrappers_or_wrapper = pyfunc(*arg_wrappers)
        except UnwrapStackEmptyException:
            next_unwrap_stack.append(0)
        except ValueError as e:
            next_unwrap_stack[-1] = unpack_error_num_expected(e)
        
        if output_wrappers_or_wrapper is not None:
            assert len(unwrap_stack) == 0

            if isinstance(output_wrappers_or_wrapper, tuple):
                output_vars = tuple(_resolve_wrapper(w).var for w in output_wrappers_or_wrapper)
            else:
                output_vars = (_resolve_wrapper(output_wrappers_or_wrapper).var,)
            
            for sw in tuple(suspended_wrappers.values()):
                sw.as_singleton()
            
            assert stack_frame is global_construction_stack.pop()
            
            return (tuple(statements), output_vars)
        else:
            assert stack_frame is global_construction_stack.pop()

def _make_def(stack_frame : ConstructionStackFrame, func : Function, f_name : str) -> Var:
    f_var = var(f_name)

    stmt = "def", f_var, func
    stack_frame[0].append(stmt)
    
    return f_var

def _make_call(stack_frame : ConstructionStackFrame, call_name : str, f : Var, args : Vars, ret_names : Tuple[str, ...]) -> Vars:
    rets = tuple(var(n) for n in ret_names)

    stmt = "call", call_name, rets, f, args
    stack_frame[0].append(stmt)

    return rets

def _make_pack(stack_frame : ConstructionStackFrame, comps : Vars, p_name : str) -> Var:
    ret = var(p_name)

    stmt = "pack", ret, comps
    stack_frame[0].append(stmt)

    return ret

def _make_unpack(stack_frame : ConstructionStackFrame, p : Var, comp_names : Tuple[str, ...]) -> Vars:
    rets = tuple(var(n) for n in comp_names)

    stmt = "unpack", rets, p
    stack_frame[0].append(stmt)

    return rets

def _make_prim(stack_frame : ConstructionStackFrame, pyobj : Object, out_name : str) -> Var:
    output = var(out_name)

    stmt = "prim", output, pyobj
    stack_frame[0].append(stmt)

    return output

def _make_loop(stack_frame : ConstructionStackFrame, init : Var, step : Var, out_name : str) -> Var:
    output = var(out_name)

    stmt = "loop", output, init, step
    stack_frame[0].append(stmt)

    return output


@prog
def loop_step(loop_step : W, init : W, step : W) -> Ws:
    @func
    def case_cont(state : W) -> Ws:
        return loop_step(loop_step, state, step)
    @func
    def case_done(res : W) -> Ws:
        return res
    return step(init)(case_cont, case_done)

@prog
def loop(init : W, step : W) -> Ws:
    return loop_step(loop_step, init, step)