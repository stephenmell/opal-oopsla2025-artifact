from env import *
from syntax import *
from formatting import *
import semantics
from syntax_builder_varify import *
from trace_printing import *

@varify
def ex_two(zero : Var, succ : Var, one : Var, two : Var) -> Function:
    return ((zero, succ),((
        ("call", "succ0", (one,), succ, (zero,)),
        ("call", "succ1", (two,), succ, (one,)),
    ),(two,)))

@varify
def ex_three_weird(zero : Var, succ : Var, one : Var, two : Var, foo : Var, prev : Var, foo_s0 : Var, foo_s1 : Var) -> Function:
    return ((zero, succ),((
        ("def", foo, ((prev,), ((
            ("call", "succ0", (foo_s0,), succ, (prev,)),
            ("call", "succ1", (foo_s1,), succ, (foo_s0,)),
        ), (foo_s1,)))),
        ("call", "succ0", (one,), succ, (zero,)),
        ("call", "foo0", (two,), foo, (one,)),
    ),(two,)))

@varify
def ex_add(zero : Var, succ : Var, a : Var, b : Var, ret : Var, s0 : Var, s1 : Var) -> Function:
    return ((a,b,), ((
        ("def", ret, ((zero, succ,), ((
            ("call", "a0", (s0,), a, (zero, succ,)),
            ("call", "b0", (s1,), b, (s0, succ,)),
        ), (s1,)))),
    ), (ret,)))

@varify
def ex_add_test_0(add : Var, two : Var, ret : Var) -> Function:
    return (), ((
        ("def", add, ex_add),
        ("def", two, ex_two),
        ("call", "add0", (ret,), add, (two, two,)),
    ), (ret,))

@varify
def ex_add_test_1(zero : Var, succ : Var, add : Var, two : Var, four : Var, ret : Var) -> Function:
    return (zero, succ,), ((
        ("def", add, ex_add),
        ("def", two, ex_two),
        ("call", "add0", (four,), add, (two, two,)),
        ("call", "unwrap", (ret,), four, (zero, succ,)),
    ), (ret,))

@varify
def ex_prod_test_1(a : Var, b : Var, c : Var, p1 : Var, p2 : Var, p3 : Var, x : Var, y : Var, z : Var) -> Function:
    return (a, b, c,), ((
        ("pack", p1, (a,b,)),
        ("pack", p2, (p1,c,)),
        ("unpack", (p3, z,), p2),
        ("unpack", (x, y,), p3),
    ), (x, y, z))

if __name__ == "__main__":
    # il_print(ppil_function(ex_add_test))
    # il_print(ppil_function(copy_function(ex_add_test, {})))
    # il_print(ppil_function(substitute_function(ex_add_test, {})))
    # il_print(ppil_function(semantics.step_cbv_weak(ex_add_test_0)))

    # print_trace(ex_three_weird, semantics.reduce_cbv_weak)
    # print_trace(ex_add_test_0, semantics.reduce_cbv_weak)
    print_trace(ex_add_test_1, semantics.reduce_cbv_weak)

    # print_trace(ex_prod_test_1, semantics.reduce_cbv_weak)