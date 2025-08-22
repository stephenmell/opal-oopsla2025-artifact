from env import *
from nli_nat import *
from nli_list import *
from primout import *
from formatting import *
from trace_printing import *
import semantics

@prog
def test_prim() -> Ws:
    @prim
    def str_cat(a : Object, b : Object) -> Body:
        assert isinstance(a, str)
        assert isinstance(b, str)
        
        return primout(a + b)
    return str_cat(prim("alpha"), prim("beta"))

@prog
def test_loop() -> Ws:
    init = prim(0)
    @prim
    def step(n : Object) -> Body:
        assert isinstance(n, int)

        res = n + 1
        if res > 3:
            return primout_inr(res)
        else:
            return primout_inl(res)
    return loop(init, step)

if __name__ == "__main__":
    # expr = isolate_prog(test_prim)
    expr = isolate_prog(test_loop)
    # semant = semantics.reduce_cbv_weak_sync
    semant = semantics.reduce_nli_sync
    # print_func(expr)
    print_twocolumn_trace(expr, semant)