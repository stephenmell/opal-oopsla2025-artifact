from env import *
from syntax import *
from formatting import *
import semantics
import sys
from trace_printing import *

from syntax_builder_simple import *
# @dataclass(frozen = True)
# class Sym:
#     def __getitem__(self, s : str) -> "Sym":
#         return self
#     def __call__(self, *args : "Syms") -> Tuple["Sym"]:
#         assert False
#     def __iter__(self) -> Iterator["Sym"]:
#         return SymIter(self)
# 
# @dataclass
# class SymIter:
#     parent : Sym
#     constitutents : List[Sym] = []
#     def __iter__(self) -> "SymIter":
#         return self
#     def __next__(self) -> Sym:
#         ret = Sym()
#         self.constitutents.append(ret)
#         return ret
# 
# Syms : TypeAlias = Union[Sym, Tuple["Syms", ...]]


@prog
def ex_two(zero : Var, succ : Var) -> Vars:
    @func
    def dummy(foo : Var) -> Vars:
        return ()
    call(0, "dummy0", dummy, zero)
    one, = call(1, "succ0", succ, zero)
    two, = call(1, "succ1", succ, one)
    return two,

if False:
    il_as_lines(ppil_function(ex_two()))

@prog
def ex_zero(init : Var, incr : Var) -> Vars:
    return init,

@prog
def ex_succ(n : Var) -> Vars:
    @func
    def ret(init : Var, incr : Var) -> Vars:
        new_n, = call(1, "n0", n, init, incr)
        ret, =  call(1, "incr0", incr, new_n)
        return ret,
    return ret,

@prog
def ex_nat_test_1() -> Vars:
    zero = include("zero", ex_zero)
    succ = include("succ", ex_succ)
    one, = call(1, "succ0", succ, zero)
    two, = call(1, "succ1", succ, one)
    return two,

if False:
    # il_print(ppil_function(ex_nat_test_1()))
    print_trace(ex_nat_test_1(), semantics.reduce_cbv_weak)
    sys.exit(0)

@prog
def ex_nat_stream() -> Vars:
    init = include("zero", ex_zero)
    succ = include("succ", ex_succ)
    @func
    def next(prev : Var) -> Vars:
        next, = call(1, "succ0", succ, prev)
        return next,
    stream = pack("stream", (init, next))
    return stream,

@prog
def ex_stream_pick(stream : Var) -> Vars:
    init, next, = unpack(2, stream)
    one, = call(1, "next0", next, init)
    two, = call(1, "next1", next, one)
    three, = call(1, "next2", next, two)
    return three,

@prog
def ex_stream_test_1(init : Var, incr : Var) -> Vars:
    stream_factory = include("stream", ex_nat_stream)
    stream, = call(1, "stream_factory0", stream_factory)
    third = include("pick", ex_stream_pick)
    res, = call(1, "pick0", third, stream)
    final, = call(1, "res0", res, init, incr)
    return final,

if __name__ == "__main__":
    # il_print(ppil_function(ex_stream_test_1()))
    print_trace(ex_stream_test_1(), semantics.reduce_cbv_weak)