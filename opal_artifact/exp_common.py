from types import SimpleNamespace
from env import *
from env_openai import *
import time as time
from datetime import datetime
from syntax_builder_haxx import *
from ffi_adaptors import *
from nli_list import *
from nli_nat import *
from nli_sum import *
import json as json
import codecs

def exp_common_init(OPENAI_ASYNC):
    @wrap_foreign(adapt_prim)
    def str_cat(*l : str) -> str:
        for s in l:
            assert isinstance(s, str), s
        return "".join(l)

    @prog
    def str_from_clist(l : W) -> Ws:
        return l(prim(""), str_cat)

    MODEL_NAME = "gpt-3.5-turbo"

    # SYSTEM_PROMPT = f"""You are ChatGPT, a large language model trained by OpenAI, based on the GPT-3.5 architecture. Knowledge cutoff: 2021-09 Current date: {datetime.now().date()}"""
    SYSTEM_PROMPT = f"""You are ChatGPT, a large language model trained by OpenAI, based on the GPT-3.5 architecture. Knowledge cutoff: 2021-09 Current date: 2024-10-01"""

    _next_ident = 0
    async def do_simple_gpt(prompt : str) -> AsyncIterable[str]:
        nonlocal _next_ident
        ident = _next_ident
        _next_ident += 1

        # print("\n", ident, ">> GPT")
        stream = await OPENAI_ASYNC.chat.completions.create(
            model="gpt-3.5-turbo",
            # model="gpt-4",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            stream=True,
            temperature=0.0,
        )
        async for chunk in stream:
            content = chunk.choices[0].delta.content
            if content is not None:
                # print("\n", ident, ">>", repr(content))
                for c in content:
                    yield c
        # print("\n", ident, "<< GPT")

    PromptMaker = typing.Union[
        Callable[[], str],
        Callable[[str], str]
    ]
    def make_gpt_call_stream(name : str, prompt_maker : PromptMaker):
        def ret(*args : str) -> AsyncIterable[str]:
            return do_simple_gpt(prompt_maker(*args))
        ret.__name__ = name
        return wrap_foreign_async_iter(adapt_prim)(ret)
        
    # This version is extremely slow
    # def make_gpt_call_nostream(name : str, prompt_maker : PromptMaker):
    #     async def ret(*args : str) -> AsyncIterable[str]:
    #         out : List[str] = []
    #         async for c in do_simple_gpt(prompt_maker(*args)):
    #             out.append(c)
    #         for c in out:
    #             yield c
    #     ret.__name__ = name
    #     return wrap_foreign_async_iter(adapt_prim)(ret)

    def make_gpt_call_nostream(name : str, prompt_maker : PromptMaker):
        async def ret(*args : str) -> IList[str]:
            out : List[str] = []
            async for c in do_simple_gpt(prompt_maker(*args)):
                out.append(c)

            return tuple(out)
        ret.__name__ = name
        return wrap_foreign_async(adapt_list(adapt_prim))(ret)

    def make_gpt_call_pystr(name : str, prompt_maker : PromptMaker):
        async def ret(*args : str) -> str:
            out : List[str] = []
            async for c in do_simple_gpt(prompt_maker(*args)):
                out.append(c)

            return "".join(out)
        ret.__name__ = name
        return wrap_foreign_async(adapt_prim)(ret)
            
    @wrap_foreign_async(adapt_bool)
    async def eq(a : Object, b : Object):
        return a == b

    @prog
    def split_str_nostream(l : W, delim : W) -> Ws:
        out = nli_list_nil
        cur = nli_list_nil
        @func
        def each(prev : W, value : W) -> Ws:
            out, cur = unpack(prev)

            @func
            def case_is_delim() -> Ws:
                out2 = nli_list_cons(out, cur)
                cur2 = nli_list_nil
                return pack(out2, cur2)

            @func
            def case_not_delim() -> Ws:
                cur2 = nli_list_cons(cur, value)
                return pack(out, cur2)

            return eq(value, delim)(case_not_delim, case_is_delim)
        out, cur = unpack(l(pack(out, cur), each))
        return nli_list_cons(out, cur)

    @prog
    def split_str_stream(l : W, delim : W) -> Ws:
        @func
        def out(self : W, append : W) -> Ws:
            cur = nli_list_nil
            @func
            def each(prev : W, value : W) -> Ws:
                self, cur = unpack(prev)

                @func
                def case_is_delim() -> Ws:
                    self2 = append(self, cur)
                    cur2 = nli_list_nil
                    return pack(self2, cur2)

                @func
                def case_not_delim() -> Ws:
                    cur2 = nli_list_cons(cur, value)
                    return pack(self, cur2)

                return eq(value, delim)(case_not_delim, case_is_delim)
            self, cur = unpack(l(pack(self, cur), each))
            self = append(self, cur)
            return self
        return out

    @wrap_foreign(adapt_list(adapt_prim))
    def split_str_pystr(l : str, delim : str) -> IList[str]:
        assert len(delim) == 1
        cur = ""
        out : List[str] = []

        for c in l:
            if c == delim:
                out.append(cur)
                cur = ""
            else:
                cur += c
        out.append(cur)

        return tuple(out)


    @prog
    def stutter_list_stream(l : W) -> Ws:
        @func
        def out(self : W, append : W) -> Ws:
            @func
            def each_item(self : W, x : W) -> Ws:
                self = append(self, x)
                self = append(self, x)
                return self
            self = l(self, each_item)
            return self
        return out

    @prog
    def join_lists_with_delim_stream(ls : W, d : W) -> Ws:
        @func
        def out(self : W, append : W) -> Ws:
            @func
            def each_l(self : W, l : W) -> Ws:
                @func
                def each_char_1(self : W, c : W) -> Ws:
                    self = append(self, c)
                    return self
                self = l(self, each_char_1)
                self = append(self, d)
                return self
            self = ls(self, each_l)
            return self
        return out

    @prog
    def join_lists_with_delim_pystr(l : W, d : W) -> Ws:
        @func
        def each(s : W, v : W) -> Ws:
            return str_cat(s, v, d)
        return l(prim(""), each)

    @wrap_foreign_async(adapt_prim)
    async def f_print_char_py(dummy : Object, x : Object):
        assert dummy is None, dummy
        print(x, end = "")
        return None

    @prog
    def fprintline_str(fd : W, l : W) -> Ws:
        # return f_print_line_py(fd, str_from_clist(l))
        fd = l(fd, f_print_char_py)
        fd = f_print_char_py(fd, prim("\n"))
        return fd

    @wrap_foreign_async(adapt_prim)
    async def fprintline_pystr(dummy : Object, x : Object):
        assert dummy is None, dummy
        print(x)
        return None


    @wrap_foreign_async(adapt_prim)
    async def foutput_print_char_py(dummy : Object, x : Object):
        assert dummy is None, dummy
        print(x, end = "")
        do_foutput(x)
        return None

    @prog
    def foutput_printline_str(fd : W, l : W) -> Ws:
        # return f_print_line_py(fd, str_from_clist(l))
        fd = l(fd, foutput_print_char_py)
        fd = f_print_char_py(fd, prim("\n"))
        return fd

    @wrap_foreign_async(adapt_prim)
    async def foutput_printline_pystr(dummy : Object, x : Object):
        assert dummy is None, dummy
        assert isinstance(x, str)
        print(x)
        for c in x:
            do_foutput(c)
        return None

    @wrap_foreign_async(adapt_prim)
    async def fd_write_char(fd_l : Linear[asyncio.StreamWriter], c : str):
        assert isinstance(c, str)
        fd = fd_l.use()
        fd.write(c.encode('utf-8'))
        await fd.drain()
        return Linear(fd)

    @wrap_foreign_async(adapt_prims)
    async def fd_write_close(fd_l : Linear[asyncio.StreamWriter]):
        fd = fd_l.use()
        fd.close()
        await fd.wait_closed()
        return ()

    @prog
    def fd_write_str(fd : W, l : W) -> Ws:
        fd = l(fd, fd_write_char)
        () = fd_write_close(fd)
        return ()

    @wrap_foreign_async(adapt_prims)
    async def fd_write_pystr(fd_l : Linear[asyncio.StreamWriter], s : str):
        assert isinstance(s, str)
        fd = fd_l.use()
        for c in s:
            fd.write(c.encode('utf-8'))
            await fd.drain()
        fd.close()
        await fd.wait_closed()
        return ()

    @wrap_foreign_async_iter(adapt_prim)
    async def fd_read_str(fd_l : Linear[asyncio.StreamReader]):
        fd = fd_l.use()
        dec = codecs.getincrementaldecoder('utf-8')()
        while (b := await fd.read(1)):
            s = dec.decode(b)
            for c in s:
                yield c
        s = dec.decode(b'', True)
        for c in s:
            yield c

    @wrap_foreign_async(adapt_prim)
    async def fd_read_pystr(fd_l : Linear[asyncio.StreamReader]):
        fd = fd_l.use()
        out = await fd.read(-1)
        return out.decode('utf-8')

    @wrap_foreign_async(adapt_prims)
    async def create_process(cmd : bytes, *args : bytes):
        proc = await asyncio.create_subprocess_exec(
            cmd, *args,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
        )
        return Linear(proc.stdin), Linear(proc.stdout)


    OUTPUT_TIMINGS : List[float] = []

    def get_timings(t_start : float):
        timings = tuple(t - t_start for t in OUTPUT_TIMINGS)
        OUTPUT_TIMINGS.clear()
        return timings
    # @wrap_foreign_async(adapt_prim)
    # async def f_output(dummy : Object, x : Object):
    #     assert dummy is None
    #     OUTPUT_TIMINGS.append(time.perf_counter())
    #     return None

    # @prog
    # def f_output_chunk(fd : W, l : W) -> Ws:
    #     return f_output(fd, str_from_clist(l))
    #     # return l(prim(None), f_output)
    #     # I think the following is slow because too many characters pile up in the term waiting for printing. Whereas the preceeding two dispose of these chars.
    #     # return l(fd, f_output)


    @wrap_foreign_async(adapt_prim)
    async def _foutputnow_char(dummy : Object, x : Object):
        assert dummy is None
        do_foutput(x)
        return None

    @prog
    def foutput_str(dummy : W, l : W) -> Ws:
        @func
        def each(dummy : W, c : W) -> Ws:
            return _foutputnow_char(dummy, c)
        return l(dummy, each)

    @wrap_foreign(adapt_prim)
    def foutput_pystr(dummy : Object, l : str) -> None:
        assert dummy is None
        for c in l:
            do_foutput(c)
        return None

    def do_foutput(c : Object):
        # TODO: exp_speak will opportunistically output linefeeds even before there's real output
        # if c != "\n":
        OUTPUT_TIMINGS.append(time.perf_counter())

    @wrap_foreign(adapt_prim)
    def fpause(_dummy : None):
        input("FPAUSE >>")
        return None

    @dataclass
    class PartialToolCall:
        ident : str

    def do_simple_gpt_tool(
        tool_spec : ChatCompletionToolParam,
        messages : typing.Any,
    ):
        resp_queue : asyncio.Queue[Optional[str]] = asyncio.Queue()
        tu_queue : asyncio.Queue[Optional[Tuple[str, str, str]]] = asyncio.Queue()

        async def receiver():
            stream = await OPENAI_ASYNC.chat.completions.create(
                model=MODEL_NAME,
                # messages=[
                #     {"role": "system", "content": SYSTEM_PROMPT},
                #     {"role": "user", "content": prompt},
                # ],
                messages = messages,
                stream=True,
                temperature = 0.0,
                tools=(tool_spec,),
                tool_choice="auto",
            )

            calls : Dict[int, List[str]] = {}

            async for chunk in stream:
                delta = chunk.choices[0].delta
                if delta.content is not None:
                    resp_queue.put_nowait(delta.content)
                if delta.tool_calls is not None:
                    for call in delta.tool_calls:
                        if call.index not in calls:
                            calls[call.index] = ["", "", ""]
                        call_vals = calls[call.index]

                        if call.id is not None:
                            call_vals[0] += call.id
                        
                        if call.function is not None:
                            if call.function.name is not None:
                                call_vals[1] += call.function.name

                            if call.function.arguments is not None:
                                call_vals[2] += call.function.arguments

            resp_queue.put_nowait(None)

            for ident, func, arg_json in calls.values():
                arg_parsed = json.loads(arg_json)
                assert isinstance(arg_parsed, dict)
                arg, = cast(arg_parsed.values())
                assert isinstance(arg, str)
                tu_queue.put_nowait((ident, func, arg))
            tu_queue.put_nowait(None)

        asyncio.create_task(receiver())

        async def ret_resp() -> AsyncIterable[str]:
            done = False
            while not done:
                x = await resp_queue.get()
                if x is None:
                    done = True
                else:
                    yield x
                resp_queue.task_done()

        # async def ret_tu() -> AsyncIterable[Tuple[str, str, str]]:
        async def ret_tu() -> AsyncIterable[str]:
            done = False
            while not done:
                x = await tu_queue.get()
                if x is None:
                    done = True
                else:
                    yield x[2]
                tu_queue.task_done()

        return ret_resp(), ret_tu()

    do_simple_gpt_tool_wrapped = wrap_foreign(adapt_prims)(do_simple_gpt_tool)

    @wrap_foreign_async_iter(adapt_prim)
    async def convert_aiter_to_list_stream(ai : AsyncIterable[Object]):
        async for c in ai:
            yield c

    @wrap_foreign_async(adapt_list(adapt_prim))
    async def convert_aiter_to_list_nostream(ai : AsyncIterable[Object]):
        out : List[Object] = []
        async for c in ai:
            out.append(c)
        return tuple(out)

    @prog
    def gpt_simple_tool_stream(tool_spec : W, messages : W) -> Ws:
        resp_aiter, tools_aiter = do_simple_gpt_tool_wrapped(tool_spec, messages)
        return convert_aiter_to_list_stream(resp_aiter), convert_aiter_to_list_stream(tools_aiter)

    @prog
    def gpt_simple_tool_nostream(tool_spec : W, messages : W) -> Ws:
        resp_aiter, tools_aiter = do_simple_gpt_tool_wrapped(tool_spec, messages)
        return convert_aiter_to_list_nostream(resp_aiter), convert_aiter_to_list_nostream(tools_aiter)


    @wrap_foreign(adapt_prim)
    def message_list_append_tool_call(
        messages : IList[ChatCompletionMessageParam],
        # tool_call : ChatCompletionMessageToolCall,
        result : str,
    ):
        return messages + ({
            # "tool_call_id": tool_call.id,
            # "role": "tool",
            # "name": tool_call.function.name,
            # "content": result,
            "role": "system",
            "content": "Tool result: " + result,
        },)

    @wrap_foreign(adapt_prim)
    def message_list_append_assistant(
        messages : IList[ChatCompletionMessageParam],
        content : str,
        # tool_calls : IList[Tuple[str, str, str]],
    ):
        return messages + (ChatCompletionAssistantMessageParam(
            role = "assistant",
            content = content,
            # tool_calls = tuple(
            #     ChatCompletionMessageToolCallParam(
            #         id = id,
            #         function=ChatCompletionMessageToolCallParamFunction(
            #             name = name,
            #             arguments = arguments,
            #         )
            #     )
            # ),
        ),)

    # @wrap_foreign(adapt_prim)
    # def message_list_append(
    #     messages : IList[ChatCompletionMessageParam],
    #     message : ChatCompletionMessage,
    # ):
    #     return messages + (message,)


    @wrap_foreign(adapt_prim)
    def to_pypair(a : Object, b : Object) -> Tuple[Object, Object]:
        return a, b

    T = TypeVar("T")
    @wrap_foreign(adapt_prim)
    def pylist_append(tl : Tuple[T, ...], hd : T) -> Tuple[T, ...]:
        return tl + (hd,)

    @prog
    def list_id_blocking(l : W) -> Ws:
        return l(nli_list_nil, nli_list_cons)
    return SimpleNamespace(**locals())