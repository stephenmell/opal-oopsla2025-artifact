from env import *
from nli_nat import *
from nli_list import *
from formatting import *
from trace_printing import *
import semantics

@prog
def nli_silly_search_tree() -> Ws:
    three = nli_nat_lit(3)
    @func
    def expand(state : W) -> Ws:
        left = nli_nat_add(state, three)
        right = nli_nat_multiply(state, three)
        return left, right
    return pack(nli_nat_zero, expand)

@prog
def nli_stream_nth(stream : W, n : W) -> Ws:
    init, next, = unpack(stream)
    return n(init, next)

@prog
def nli_bfs(searchtree : W) -> Ws:
    searchtree_init, searchtree_expand, = unpack(searchtree)
    stream_init = pack(searchtree_init, nli_list_nil)
    @func
    def stream_next(prev_state : W) -> Ws:
        prev_node, prev_queue, = unpack(prev_state)
        child_left, child_right = searchtree_expand(prev_node)
        next_node, next_queue = nli_list_push_pop(nli_list_singleton(child_right), child_left, prev_queue)
        return pack(next_node, next_queue)
    return pack(stream_init, stream_next)

@prog
def test_bfs(init : W, append : W) -> Ws:
    search_tree = nli_silly_search_tree()
    stream = nli_bfs(search_tree)
    nth = nli_stream_nth(stream, nli_nat_lit(7))
    nth_item, _nth_queue = unpack(nth)
    return nth_item(init, append)

# @prog
# def test_bfs_big(init : W, append : W) -> Ws:
#     search_tree = nli_silly_search_tree()
#     stream = nli_bfs(search_tree)
#     nth = nli_stream_nth(stream, nli_nat_lit(300))
#     nth_item, _nth_queue = unpack(nth)
#     return nth_item(init, append)
# 
# @prog
# def test_bfs_big_mem(init : W, append : W) -> Ws:
#     search_tree = nli_silly_search_tree()
#     stream = nli_bfs(search_tree)
#     nth = nli_stream_nth(stream, nli_nat_lit(10))
#     nth_item, _nth_queue = unpack(nth)
#     return nth_item(init, append), nli_nat_lit(10000)


if __name__ == "__main__":
    expr = isolate_prog(test_bfs)
    # semant = semantics.reduce_cbv_weak_sync
    semant = semantics.reduce_nli_sync
    # print_func(expr)
    print_twocolumn_trace(expr, semant)