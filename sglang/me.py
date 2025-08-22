import sglang as sgl
from typing import List, Tuple
import time

SYSTEM_PROMPT = f"""You are ChatGPT, a large language model trained by OpenAI, based on the GPT-3.5 architecture. Knowledge cutoff: 2021-09 Current date: 2024-10-01"""


def get_cities_inner(sglbase):
    continent = "Oceania"

    s = sglbase.fork(1)[0]
    s += sgl.system(SYSTEM_PROMPT)
    s += sgl.user(
        f'What are 10 cities that are popular tourist destinations in {continent}? Please give a list of the form "CITY, COUNTRY (EXPLANATION)", with no bullets, on separate lines, with no blank lines.'
    )
    s += sgl.assistant(sgl.gen("ret", temperature=0.0, max_tokens=1000))
    return s


def get_cities_parse(resp) -> List[str]:
    return resp.split("\n")


def get_cities(sglbase) -> List[str]:
    return get_cities_parse(get_cities_inner(sglbase)["ret"])


def get_excursion(sglbase, dest: str):
    s = sglbase.fork(1)[0]
    s += sgl.system(SYSTEM_PROMPT)
    s += sgl.user(f"What are ten fun things I can do on vacation in {dest}?")
    s += sgl.assistant(sgl.gen("ret", temperature=0.0, max_tokens=1000))
    return s


@sgl.function
def me_verbatim(s):
    sglbase = s
    t_start = time.perf_counter()
    ts = []
    for city in get_cities(sglbase):
        excursion = get_excursion(sglbase, city)["ret"]
        print(excursion)
        ts.append(time.perf_counter() - t_start)
    print(f"TIMING_RESULT|{min(ts)},{max(ts)}")


@sgl.function
def me_futures(s):
    sglbase = s
    t_start = time.perf_counter()
    ts = []
    excursions_fut = []
    for city in get_cities(sglbase):
        excursions_fut.append(get_excursion(sglbase, city))
    for excursion_fut in excursions_fut:
        print(excursion_fut["ret"])
        ts.append(time.perf_counter() - t_start)
    print(f"TIMING_RESULT|{min(ts)},{max(ts)}")
