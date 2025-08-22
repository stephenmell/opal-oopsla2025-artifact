from seq_common import *
import cd_model_client

def main(ENDPOINT):
    t_start = time.perf_counter()
    ts = []

    for i in range(10):
        gen_toks = ()
        while True:
            next_tok = cd_model_client.do_sample_sync(ENDPOINT, cd_model_client.PROMPT_TOKS + tuple(gen_toks))
            next_tok_str = cd_model_client.from_toks((next_tok,))

            next_gen = gen_toks + (next_tok,)
            next_gen_str = cd_model_client.from_toks(next_gen)
            parseable_prefix = cd_model_client.is_parseable_prefix(next_gen_str)
            if parseable_prefix:
                print(next_tok_str)
                ts.append(time.perf_counter() - t_start)
                gen_toks = next_gen
                if cd_model_client.is_parseable_complete(next_gen_str):
                    break
    return min(ts), max(ts)

if __name__ == "__main__":
    t_min, t_max = main("http://localhost:5001/model")
    print(f"{t_min:0.3f}, {t_max:0.3f}")