from exp_common import *

def construct(exp_common_inst):
    split_str = exp_common_inst.split_str_stream
    make_gpt_call = exp_common_inst.make_gpt_call_stream
    foutput_printline = exp_common_inst.foutput_printline_str
    to_str = exp_common_inst.str_from_clist

    get_ds_raw = make_gpt_call("get_ds_raw", lambda continent: f"What are 10 cities that are popular tourist destinations in {continent}? Please give a list of the form \"CITY, COUNTRY (EXPLANATION)\", with no bullets, on separate lines, with no blank lines.")
    get_ft = make_gpt_call("get_ft", lambda dest: f"What are ten fun things I can do on vacation in {dest}?")

    @prog
    def get_ds(continent : W) -> Ws:
        return split_str(get_ds_raw(continent), prim("\n"))

    @prog
    def main() -> Ws:
        stdout = prim(None)
        dests = get_ds(prim("Oceania"))
        @func
        def each_dest(stdout : W, dest : W) -> Ws:
            fun_thing = get_ft(to_str(dest))
            stdout = foutput_printline(stdout, fun_thing)
            return stdout
        stdout = dests(stdout, each_dest)
        return ()

    return isolate_prog(main)