from env import *
from nli_nat import *
from formatting import *
from trace_printing import *
from primout import *
import semantics

@prog
def test_simple(a : W, b : W, c : W) -> Ws:
    ab = pack(a, b)
    bc = pack(b, c)
    bcab = pack(bc, ab)
    _bc2, ab2 = unpack(bcab)
    cab = pack(c, ab2)
    c2, ab3 = unpack(cab)
    a2, b2 = unpack(ab3)
    ababc = pack(ab3, a2, b2, c2)
    ab4, a3, b3, c3 = unpack(ababc)
    return ababc, ab4, a3, b3, c3,

@prog
def test_func(a : W, b : W, c : W) -> Ws:
    @func
    def swap_pair(p : W) -> Ws:
        x, y = unpack(p)
        ret = pack(y, x)
        return ret

    ab = pack(a, b)

    ij = swap_pair(ab)
    i, j = unpack(ij)

    return i, j

@prog
def test_loop(a : W, b : W, c : W) -> Ws:
    @func
    def swap_pair(p : W) -> Ws:
        x, y = unpack(p)
        ret = pack(y, x)
        return ret

    ab = pack(a, b)
    zero = prim(0)

    init = pack(zero, ab)
    @func
    def loop_body(prev : W) -> Ws:
        prev_counter, prev_data = unpack(prev)
        next_data = swap_pair(prev_data)

        @prim
        def test(n : Object) -> Body:
            assert isinstance(n, int)

            res = n + 1
            is_done = res > 100

            if is_done:
                return primout_inr(res)
            else:
                return primout_inl(res)

        b = test(prev_counter)
        @func
        def case_cont(next_counter : W) -> Ws:
            next = pack(next_counter, next_data)
            @func
            def ret(cont : W, done : W) -> Ws:
                return cont(next)
            return ret,
        @func
        def case_done(next_counter : W) -> Ws:
            @func
            def ret(cont : W, done : W) -> Ws:
                return done(next_data)
            return ret
        return b(case_cont, case_done)
    
    ij = loop(init, loop_body)
    i, j = unpack(ij)

    return i, j

# expr = isolate_prog(test_simple)
# expr = isolate_prog(test_func)
expr = isolate_prog(test_loop)
# semant = semantics.reduce_cbv_weak_sync
semant = semantics.reduce_nli_sync
# print_func(expr)
print_twocolumn_trace(expr, semant)