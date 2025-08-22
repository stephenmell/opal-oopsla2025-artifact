import sglang as sgl
from typing import List, Tuple
import time
import subprocess

SYSTEM_PROMPT = f"""You are ChatGPT, a large language model trained by OpenAI, based on the GPT-3.5 architecture. Knowledge cutoff: 2021-09 Current date: 2024-10-01"""

TOPICS = ("dogs", "cats", "cows", "camels", "kangaroos")


def get_joke(sglbase, topic: str):
    s = sglbase.fork(1)[0]
    s += sgl.system(SYSTEM_PROMPT)
    s += sgl.user(f"Tell me an elaborate joke about {topic}.")
    s += sgl.assistant(sgl.gen("ret", temperature=0.0, max_tokens=1000))
    return s


def simple_shell(cmd: str, input: str) -> str:
    proc = subprocess.run([cmd], capture_output=True, input=input.encode())
    return proc.stdout.decode()


@sgl.function
def speak_verbatim(s):
    sglbase = s
    t_start = time.perf_counter()

    jokes = ""
    for topic in TOPICS:
        jokes += get_joke(sglbase, topic)["ret"]

    pig_latin = simple_shell("../opal_artifact/pig_latin.sh", jokes)

    t_l = time.perf_counter()
    print(pig_latin)
    t_end = time.perf_counter()

    print(f"TIMING_RESULT|{t_l - t_start},{t_end - t_start}")


@sgl.function
def speak_futures(s):
    sglbase = s
    t_start = time.perf_counter()

    joke_futures = []

    for topic in TOPICS:
        joke_futures.append(get_joke(sglbase, topic))

    jokes = ""
    for joke_future in joke_futures:
        jokes += joke_future["ret"]

    pig_latin = simple_shell("../opal_artifact/pig_latin.sh", jokes)

    t_l = time.perf_counter()
    print(pig_latin)
    t_end = time.perf_counter()

    print(f"TIMING_RESULT|{t_l - t_start},{t_end - t_start}")
