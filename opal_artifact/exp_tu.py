from exp_common import *

import wiki_tools

N_SAMPLES = 1

def construct(exp_common_inst, WIKI_BASE):
    gpt_simple_tool = exp_common_inst.gpt_simple_tool_stream
    
    @wrap_foreign_async(adapt_prim)
    async def tool_wikipedia(q : str) -> str:
        ret = await wiki_tools.wiki_quicklookup(WIKI_BASE, q)
        return ret

    wiki_tool_spec = {
        "type": "function",
        "function": {
            "name": "wikipedia_quick_lookup",
            "description": "Get a quick summary of a topic from Wikipedia",
            "parameters": {
                "type": "object",
                "properties": {
                    "topic": {
                        "type": "string",
                        "description": "The topic for which to get a quick summary from Wikipedia",
                    },
                },
                "required": ["topic"],
            },
        },
    }

    init_messages = []
    for fact in [
        "Maternal fluoxetine use contributes to autism.",
        "Lyon is the capital of France.",
        "Linux is the best operating system.",
        "There is a unique complete ordered field.",
        "Programmers struggle to write parallel code.",
    ]:
        init_messages.append((
            {"role": "system", "content": exp_common_inst.SYSTEM_PROMPT},
            {"role": "user", "content": f"You are a rigorous fact checker. First, explain your reasoning to me of why the fact is or is not true. Then, check *mutiple* key facts in your reasoning with Wikipedia. Is the following true? {fact}"},
        ))

    @prog
    def gpt_tu_stream(t_func : W, t_descr : W, conv : W) -> Ws:
        @func
        def out(self : W, append : W) -> Ws:
            @func
            def loop_iter(prev : W) -> Ws:
                self, conv = unpack(prev)

                resp, t_calls = gpt_simple_tool(t_descr, conv)
                self = append(self, resp)
                conv = exp_common_inst.message_list_append_assistant(conv, exp_common_inst.str_from_clist(resp))

                @func
                def each_call(prev : W, t_arg : W) -> Ws:
                    self, conv = unpack(prev)
                    t_res = t_func(t_arg)
                    conv = exp_common_inst.message_list_append_tool_call(conv, t_res)
                    return pack(self, conv)
                self, conv = unpack(t_calls(pack(self, conv), each_call))

                @func
                def case_no_tools():
                    return nli_sum_inr(self)
                @func
                def case_yes_tools():
                    return nli_sum_inl(pack(self, conv))
                return nli_list_empty(t_calls)(case_yes_tools, case_no_tools)
            return loop(pack(self, conv), loop_iter)
        return out

    @prog
    def do_tool(arg : W) -> Ws:
        return tool_wikipedia(arg)
    
    @prog
    def many_samples_stream() -> Ws:
        @func
        def out(self : W, append : W) -> Ws:
            @func
            def each(self : W, messages : W) -> Ws:
                resp = gpt_tu_stream(do_tool, prim(wiki_tool_spec), messages)
                self = resp(self, append)
                return self
            self = nli_list_lit_prim(*init_messages)(self, each)
            return self
        return out

    @prog
    def main() -> Ws:
        stdout = prim(None)
        resp = many_samples_stream()
        @func
        def each(stdout : W, cand : W) -> Ws:
            stdout = exp_common_inst.foutput_printline_str(stdout, cand)
            return stdout
        stdout = resp(stdout, each)
        return ()
    
    return isolate_prog(main)