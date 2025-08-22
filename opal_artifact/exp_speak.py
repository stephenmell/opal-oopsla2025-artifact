from exp_common import *

def construct(exp_common_inst):
    make_gpt_call = exp_common_inst.make_gpt_call_stream
    fd_write = exp_common_inst.fd_write_str
    fd_read = exp_common_inst.fd_read_str
    foutput_printline = exp_common_inst.foutput_printline_str
    str_concat = nli_list_concat
    
    gpt_joke_about = make_gpt_call("gpt_joke", lambda topic: "Tell me an elaborate joke about " + topic + ".")
        
    @prog
    def simple_shell(cmd : W, inp : W) -> Ws:
        stdin, stdout = exp_common_inst.create_process(cmd)
        () = fd_write(stdin, inp)
        return fd_read(stdout)

    TOPICS = ("dogs", "cats", "cows", "camels", "kangaroos")    
    @prog
    def speak_jokes() -> Ws:
        stdout = prim(None)

        topics = nli_list_lit_prim(*TOPICS)
        @func
        def each_topic(jokes : W, topic : W) -> Ws:
            return str_concat(jokes, gpt_joke_about(topic))
        jokes = topics(nli_list_nil, each_topic)
        pig_latin = simple_shell(prim(b"./pig_latin.sh"), jokes)
        stdout = foutput_printline(stdout, pig_latin)
        return ()
    
    return isolate_prog(speak_jokes)