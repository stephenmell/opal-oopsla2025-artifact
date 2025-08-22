from env import *
from syntax_builder_haxx import *

@prog
def nli_sum_false() -> Ws:
    return func(lambda inl, inr: inl())

@prog
def nli_sum_true() -> Ws:
    return func(lambda inl, inr: inr())

@prog
def nli_sum_inl(x : W) -> Ws:
    return func(lambda inl, inr: inl(x))

@prog
def nli_sum_inr(x : W) -> Ws:
    return func(lambda inl, inr: inr(x))

@prog
def nli_sum_or(a : W, b : W) -> Ws:
    @func
    def a_false() -> Ws:
        return b
    @func
    def a_true() -> Ws:
        return nli_sum_true()
    return a(a_false, a_true)

if __name__ == "__main__":
    from trace_printing import print_func
    print("nli_sum_inl:")
    print_func(isolate_prog(nli_sum_inl))
    print()
    print("nli_sum_inr:")
    print_func(isolate_prog(nli_sum_inr))