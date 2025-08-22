from env import *
from nli_nat import *
from formatting import *
from trace_printing import *
import semantics

@prog
def test_add(init : W, incr : W) -> Ws:
    three = nli_nat_lit(3)
    seven = nli_nat_lit(7)
    ret = nli_nat_add(seven, three)
    return ret(init, incr)

@prog
def test_multiply(init : W, incr : W) -> Ws:
    three = nli_nat_lit(3)
    seven = nli_nat_lit(7)
    ret = nli_nat_multiply(seven, three)
    return ret(init, incr)


if __name__ == "__main__":
    # expr = isolate_prog(test_add)
    expr = isolate_prog(test_multiply)
    # semant = semantics.reduce_cbv_weak_sync
    semant = semantics.reduce_nli_sync
    print_twocolumn_trace(expr, semant)