from env import *
from syntax_builder_haxx import *
from nli_sum import *

@prog
def nli_list_nil(init : W, append : W) -> Ws:
    return init

@prog
def nli_list_cons(tl : W, hd : W) -> Ws:
    @func
    def ret(init : W, append : W) -> Ws:
        new_tl = tl(init, append)
        ret =  append(new_tl, hd)
        return ret
    return ret

@prog
def nli_list_concat(a : W, b : W) -> Ws:
    @func
    def ret(init : W, append : W) -> Ws:
        new_a = a(init, append)
        ret = b(new_a, append)
        return ret
    return ret

@prog
def nli_list_singleton(a : W) -> Ws:
    @func
    def ret(init : W, append : W) -> Ws:
        return append(init, a)
    return ret,

@prog
def nli_list_from_pair(a : W, b : W) -> Ws:
    @func
    def ret(init : W, append : W) -> Ws:
        just_a = append(init, b)
        just_ab = append(just_a, a) # closer to the "pop" end
        return just_ab
    return ret

def nli_list_lit_prim(*l : Object) -> VarWrapper:
    def ret(init : W, append : W) -> Ws:
        ret = init
        for x in l:
            value = prim(x)
            ret = append(ret, value)
        return ret
    ret.__name__ = f"nli_list_lit_prim_{l}"
    return prog(ret)


@prog
def nli_list_pop_or_default(list : W, default : W) -> Ws:
    list_init = nli_sum_inl(pack())
    @func
    def list_append(prev : W, val : W) -> Ws:
        @func
        def case_inl(unit : W) -> Ws:
            next_tl_hd = pack(nli_list_nil, val)
            return nli_sum_inr(next_tl_hd)
        @func
        def case_inr(prev_tl_hd : W) -> Ws:
            prev_tl, prev_hd = unpack(prev_tl_hd)
            next_tl = nli_list_cons(prev_tl, prev_hd)
            next_tl_hd = pack(next_tl, val)
            return nli_sum_inr(next_tl_hd)
        return prev(case_inl, case_inr)
    list_final = list(list_init, list_append)
    @func
    def list_final_inl(unit : W) -> Ws:
        ret = pack(nli_list_nil, default)
        return ret,
    @func
    def list_final_inr(tl_hd : W) -> Ws:
        return tl_hd,
    tl_hd = list_final(list_final_inl, list_final_inr)
    tl, hd, = unpack(tl_hd)
    return tl, hd

@prog
def nli_list_push_pop(more_additions : W, addition : W, current : W) -> Ws:
    current_init = pack(addition, more_additions)
    @func
    def current_append(prev : W, value : W) -> Ws:
        prev_item, prev_list = unpack(prev)

        next_list = nli_list_cons(prev_list, prev_item)

        return pack(value, next_list)
    
    current_final = current(current_init, current_append)
    ret_item, ret_list = unpack(current_final)
    return ret_item, ret_list

@prog
def nli_list_empty(a : W) -> Ws:
    @func
    def each(_prev : W, _value : W) -> Ws:
        return nli_sum_false()
    return a(nli_sum_true(), each)

@prog
def list_build(b : W) -> Ws:
    return b

@prog
def list_fold(l : W, init : W, each : W) -> Ws:
    return l(init, each)

if __name__ == "__main__":
    from trace_printing import print_func
    print("nli_list_nil:")
    print_func(isolate_prog(nli_list_nil))
    print()
    print("nli_list_cons:")
    print_func(isolate_prog(nli_list_cons))
    print()
    print("nli_list_concat:")
    print_func(isolate_prog(nli_list_concat))
    print()
    print("nli_list_singleton:")
    print_func(isolate_prog(nli_list_singleton))
    print()
    print("nli_list_from_pair:")
    print_func(isolate_prog(nli_list_from_pair))
    print()
    print("nli_list_lit_prim(4, 2, 3):")
    print_func(isolate_prog(nli_list_lit_prim(4, 2, 3)))
    print()
    print("nli_list_pop_or_default:")
    print_func(isolate_prog(nli_list_pop_or_default))
    print()
    print("nli_list_push_pop:")
    print_func(isolate_prog(nli_list_push_pop))