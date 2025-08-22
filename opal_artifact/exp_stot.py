from exp_common import *

import tot_simple

def construct(exp_common_inst):
    @wrap_foreign_async_iter(adapt_prim)
    def generate_propose(state : str):
        return tot_simple.gpt_propose(exp_common_inst.OPENAI_ASYNC, state)
    
    @wrap_foreign_async(adapt_prim)
    def score_value(state : str):
        return tot_simple.gpt_score(exp_common_inst.OPENAI_ASYNC, state)

    @wrap_foreign(adapt_nat)
    def pynat_to_cnat(n : int) -> int:
        return n

    T = TypeVar("T")
    @wrap_foreign(adapt_list(adapt_prim))
    def nli_topk_item_scores_native(l : Tuple[Tuple[T, float], ...], k : int) -> Tuple[T, ...]:
        s = sorted(l, key = lambda p: (p[1], p[0]), reverse=True)
        ret = tuple(p[0] for p in s[0:k])
        print("TOPK")
        print("    input: ", l)
        print("    sorted: ", s)
        print("    output:", ret)
        return ret

    @prog
    def nli_topk_item_scores(l : W, k : W) -> Ws:
        @func
        def l_foreach(prev : W, item : W) -> Ws:
            value, score = unpack(item)
            return exp_common_inst.pylist_append(prev, exp_common_inst.to_pypair(value, score))
        l_py = l(prim(()), l_foreach)

        return nli_topk_item_scores_native(l_py, k)

    @prog
    def score_values(predictions : W) -> Ws:
        @func
        def ret(init : W, append : W) -> Ws:
            @func
            def for_prediction(prev : W, prediction : W) -> Ws:
                return append(prev, pack(
                    prediction,
                    score_value(prediction)
                ))
            return predictions(init, for_prediction)
        return ret

    @prog
    def do_beam_search_stream() -> Ws:
        @func
        def out(self : W, append : W):
            num_steps = prim(tot_simple.N_STEPS)
            candidates = nli_list_lit_prim(tot_simple.INITIAL_STATE)
            @func
            def for_step(prev : W) -> Ws:
                self, candidates = unpack(prev)
                @func
                def for_candidate(prev : W, candidate : W) -> Ws:
                    @func
                    def doing_add(prev : W, new_cand : W) -> Ws:
                        return nli_list_cons(prev, new_cand)
                    return generate_propose(candidate)(prev, doing_add)
                all_expanded = candidates(nli_list_nil, for_candidate)

                scored = score_values(all_expanded)

                candidates = nli_topk_item_scores(scored, prim(tot_simple.BEAM_SIZE))
                self = candidates(self, append)
                return pack(self, candidates)
                
            self, candidates = unpack(pynat_to_cnat(num_steps)(pack(self, candidates), for_step))
            return self
        return out

    do_beam_search = do_beam_search_stream
    
    @prog
    def main() -> Ws:
        tot_candidates = do_beam_search()
        stdout = prim(None)
        @prog
        def each(stdout : W, cand : W) -> Ws:
            stdout = exp_common_inst.foutput_printline_pystr(stdout, cand)
            return stdout
        stdout = tot_candidates(stdout, each)
        return ()
    
    return isolate_prog(main)