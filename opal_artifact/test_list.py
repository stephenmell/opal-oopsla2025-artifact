from env import *
from nli_list import *
from nli_nat import *
from formatting import *
from trace_printing import *
import semantics

@prog
def test_simple(init : W, append : W) -> Ws:
    a = nli_list_lit_prim(0, 4, 2)
    b = nli_list_lit_prim(1, 2)
    ret = nli_list_concat(a, b)
    return ret(init, append)

@prog
def test_pop_or_default(tl_init : W, tl_append : W) -> Ws:
    tl, _hd = nli_list_pop_or_default(nli_list_lit_prim(*range(10)), prim(42))
    return tl(tl_init, tl_append)

@prog
def test_pop_or_default_2(init : W, incr : W) -> Ws:
    @func
    def list(init : W, append : W) -> Ws:
        ret = init
        ret = append(ret, nli_nat_lit(3))
        ret = append(ret, nli_nat_lit(1))
        ret = append(ret, nli_nat_lit(2))
        return ret
    _tl, hd = nli_list_pop_or_default(list, nli_nat_zero)
    return hd(init, incr)

@prog
def test_push_pop(tl_init : W, tl_append : W) -> Ws:
    new_item, new_queue = nli_list_push_pop(
        nli_list_lit_prim(8,9),
        prim(42),
        nli_list_lit_prim(0, 1, 2),
    )
    unwrap = new_queue(tl_init, tl_append)
    return new_item, unwrap

@prog
def test_empty(case_false : W, case_true : W) -> Ws:
    return nli_list_empty(
        # nli_list_lit_prim(0, 2)
        nli_list_lit_prim()
    )(case_false, case_true)

if __name__ == "__main__":
    # expr = isolate_prog(test_simple)
    # expr = isolate_prog(test_pop_or_default)
    # expr = isolate_prog(test_pop_or_default_2)
    # expr = isolate_prog(test_push_pop)
    expr = isolate_prog(test_empty)
    # semant = semantics.reduce_cbv_weak_sync
    semant = semantics.reduce_nli_sync
    # print_func(expr)
    print_twocolumn_trace(expr, semant)