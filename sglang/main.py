import sys
import sglang as sgl

from tot import tot_verbatim, tot_futures
from me import me_verbatim, me_futures
from speak import speak_verbatim, speak_futures

benchmarks = {
    "treeofthoughts": (tot_verbatim, tot_futures),
    "cityexcursions": (me_verbatim, me_futures),
    "texttospeech": (speak_verbatim, speak_futures),
}

if __name__ == "__main__":

    BENCHMARK = sys.argv[1]
    MODE = sys.argv[2]
    GPT_URL = sys.argv[3]

    if MODE == "verbatim":
        benchmark = benchmarks[BENCHMARK][0]
    elif MODE == "futures":
        benchmark = benchmarks[BENCHMARK][1]
    else:
        assert False, MODE

    state = benchmark.run(
        backend=sgl.OpenAI(
            "gpt-3.5-turbo",
            api_key="dummy",
            base_url=GPT_URL,
        ),
    )
