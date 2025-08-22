from exp_common import *

import cd_model_client

def construct(exp_common_inst, CD_MODEL_CLIENT_ENDPOINT):
    @wrap_foreign(adapt_prim)
    def toks_cat(a : IList[int], b : IList[int]) -> IList[int]:
        return a + b

    @wrap_foreign(adapt_prim)
    def toks_append(a : IList[int], b : int) -> IList[int]:
        return a + (b,)

    @wrap_foreign_async(adapt_prim)
    async def do_sample(toks : IList[int]) -> int:
        return await cd_model_client.do_sample(CD_MODEL_CLIENT_ENDPOINT, toks)

    @wrap_foreign(adapt_prim)
    def from_tok(tok : int) -> str:
        return cd_model_client.from_toks((tok,))

    @wrap_foreign(adapt_prim)
    def from_toks(toks : IList[int]) -> str:
        return cd_model_client.from_toks(toks)

    @wrap_foreign(adapt_bool)
    def is_parseable_prefix(s : str) -> bool:
        return cd_model_client.is_parseable_prefix(s)

    @wrap_foreign(adapt_bool)
    def is_parseable_complete(s : str) -> bool:
        return cd_model_client.is_parseable_complete(s)

    @prog
    def main() -> Ws:
        stdout = prim(None)

        prompt_toks = prim(cd_model_client.PROMPT_TOKS)

        @func
        def each_sample(stdout : W) -> Ws:
            generated_toks = prim(())
            @func
            def loop_step(prev : W) -> Ws:
                stdout, generated_toks = unpack(prev)
                inp_toks = toks_cat(prompt_toks, generated_toks)
                next_tok = do_sample(inp_toks)
                next_tok_str = from_tok(next_tok)

                next_gen = toks_append(generated_toks, next_tok)
                next_gen_str = from_toks(next_gen)
                parseable_prefix = is_parseable_prefix(next_gen_str)
                @func
                def case_parseable() -> Ws:
                    new_stdout = exp_common_inst.foutput_printline_pystr(stdout, next_tok_str)
                    complete = is_parseable_complete(next_gen_str)
                    @func
                    def case_incomplete() -> Ws:
                        return nli_sum_inl(pack(new_stdout, next_gen))
                    @func
                    def case_complete() -> Ws:
                        return nli_sum_inr(new_stdout)
                    return complete(case_incomplete, case_complete)
                @func
                def case_unparseable() -> Ws:
                    return nli_sum_inl(pack(stdout, generated_toks))
                return parseable_prefix(case_unparseable, case_parseable)

            return loop(pack(stdout, generated_toks), loop_step)
        stdout = nli_nat_lit(10)(stdout, each_sample)
        return ()
    
    return isolate_prog(main)