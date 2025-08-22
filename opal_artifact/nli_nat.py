from env import *
from syntax_builder_haxx import *

@prog
def nli_nat_zero(init : W, incr : W) -> Ws:
    return init

@prog
def nli_nat_succ(n : W) -> Ws:
    @func
    def ret(init : W, incr : W) -> Ws:
        new_n = n(init, incr)
        return incr(new_n)
    return ret

def nli_nat_lit(n : int) -> VarWrapper:
    def ret(init : W, incr : W) -> Ws:
        ret = init
        for _i in range(n):
            ret = incr(ret)
        return ret
    ret.__name__ = f"nli_nat_lit_{n}"
    return prog(ret)

@prog
def nli_nat_add(a : W, b : W) -> Ws:
    @func
    def ret(init : W, incr : W) -> Ws:
        new_a = a(init, incr)
        ret = b(new_a, incr)
        return ret
    return ret

@prog
def nli_nat_multiply(a : W, b : W) -> Ws:
    @func
    def ret(init : W, incr : W) -> Ws:
        @func
        def a_incr(prev : W) -> Ws:
            return b(prev, incr)
        return a(init, a_incr)
    return ret

if __name__ == "__main__":
    from trace_printing import print_func
    print("nli_nat_zero:")
    print_func(isolate_prog(nli_nat_zero))
    print()
    print("nli_nat_succ:")
    print_func(isolate_prog(nli_nat_succ))
    print()
    print("nli_nat_lit(5):")
    print_func(isolate_prog(nli_nat_lit(5)))
    print()
    print("nli_nat_add:")
    print_func(isolate_prog(nli_nat_add))
    print()
    print("nli_nat_multiply:")
    print_func(isolate_prog(nli_nat_multiply))