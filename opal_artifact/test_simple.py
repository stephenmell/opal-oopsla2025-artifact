from env import *
from nli_nat import *
from formatting import *
from trace_printing import *
import semantics

@prog
def test_func(s : W, incr : W) -> Ws:
    @func
    def f(s : W) -> Ws:
        s = incr(s)
        return s
    s = f(s)
    return s

if __name__ == "__main__":
    expr = isolate_prog(test_func)
    # semant = semantics.reduce_cbv_weak_sync
    semant = semantics.reduce_nli_sync
    print_twocolumn_trace(expr, semant)