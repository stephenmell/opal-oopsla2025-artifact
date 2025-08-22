import sglang as sgl
from typing import List, Tuple
import time


BASE_PROMPT = "You are playing a game where, given 4 numbers, the goal is to combine them via arithmetic operations to reach 24. "
N_STEPS = 4
INITIAL_STATE = "4 5 6 10"
BEAM_SIZE = 5


def get_gpt_propose(sglbase, state):
    s = sglbase.fork(1)[0]
    s += sgl.system(
        BASE_PROMPT
        + "Each time the user gives a list of numbers, propose different actions that could be taken two combine two of them. With each proposed action, also give the numbers remaining afterward."
    )
    s += sgl.user("2 8 8 14")
    s += sgl.assistant(
        """2 + 8 = 10 | 8 10 14
8 / 2 = 4 | 4 8 14
14 + 2 = 16 | 8 8 16
2 * 8 = 16 | 8 14 16
8 - 2 = 6 | 6 8 14
14 - 8 = 6 | 2 6 8
14 /  2 = 7 | 7 8 8
14 - 2 = 12 | 8 8 12"""
    )
    s += sgl.user("3 7")
    s += sgl.assistant(
        """4 + 8 = 12 | 12
8 / 4 = 2 | 2
8 - 4 = 4 | 4
8 + 4 = 12 | 12
8 * 4 = 24 | 24
4 - 8 = -4 | -4
4 / 8 = 0.5 | 0.5
4 * 8 = 24 | 24"""
    )
    s += sgl.user(state)
    s += sgl.assistant(sgl.gen("ret", temperature=0.0, max_tokens=1000))
    return s


def parse_propose(resp):
    out = []
    for l in resp.split("\n"):
        pieces = l.split(" | ")
        if len(pieces) == 2:
            out.append(pieces[1])
    return tuple(out)


def gpt_propose(sglbase, state):
    return parse_propose(get_gpt_propose(sglbase, state)["ret"])


def get_gpt_score(sglbase, state):
    s = sglbase.fork(1)[0]
    s += sgl.system(
        BASE_PROMPT
        + "Each time the user gives a list of numbers, evaluate whether given numbers can reach 24. End your response with sure/likely/impossible on a new line."
    )
    s += sgl.user("10 14")
    s += sgl.assistant(
        """10 + 14 = 24
sure"""
    )
    s += sgl.user("11 12")
    s += sgl.assistant(
        """11 + 12 = 23
12 - 11 = 1
11 * 12 = 132
11 / 12 = 0.91
impossible"""
    )
    s += sgl.user("4 4 10")
    s += sgl.assistant(
        """4 + 4 + 10 = 8 + 10 = 18
4 * 10 - 4 = 40 - 4 = 36
(10 - 4) * 4 = 6 * 4 = 24
sure"""
    )
    s += sgl.user("4 9 11")
    s += sgl.assistant(
        """9 + 11 + 4 = 20 + 4 = 24
sure"""
    )
    s += sgl.user("5 7 8")
    s += sgl.assistant(
        """5 + 7 + 8 = 12 + 8 = 20
(8 - 5) * 7 = 3 * 7 = 21
I cannot obtain 24 now, but numbers are within a reasonable range
likely"""
    )
    s += sgl.user("5 6 6")
    s += sgl.assistant(
        """5 + 6 + 6 = 17
(6 - 5) * 6 = 1 * 6 = 6
I cannot obtain 24 now, but numbers are within a reasonable range
likely"""
    )
    s += sgl.user("10 10 11")
    s += sgl.assistant(
        """10 + 10 + 11 = 31
(11 - 10) * 10 = 10
10 10 10 are all too big
impossible"""
    )
    s += sgl.user("1 3 3")
    s += sgl.assistant(
        """1 * 3 * 3 = 9
(1 + 3) * 3 = 12
1 3 3 are all too small
impossible"""
    )
    s += sgl.user(state)
    s += sgl.assistant(sgl.gen("ret", temperature=0.0, max_tokens=1000))
    return s


def parse_score(resp):
    res = resp.split("\n")[-1].lower()
    print("GPT_SCORE:", res)
    if res == "sure":
        return 20
    elif res == "likely":
        return 1
    elif res == "impossible":
        return 0.001
    else:
        return -1


def gpt_score(sglbase, state):
    return parse_score(get_gpt_score(sglbase, state)["ret"])


def score_all(sglbase, cands: List[str]) -> List[Tuple[str, float]]:
    ret = []
    for cand in cands:
        score = gpt_score(sglbase, cand)
        ret.append((cand, score))
    return ret


def topk(l: List[Tuple[str, float]], k: int) -> List[str]:
    s = sorted(l, key=lambda p: (p[1], p[0]), reverse=True)
    ret = [p[0] for p in s[0:k]]
    return ret


@sgl.function
def tot_verbatim(s):
    sglbase = s
    t_start = time.perf_counter()
    ts = []

    frontier = [INITIAL_STATE]
    for i in range(N_STEPS):
        new_cands = []
        for s in frontier:
            for cand in gpt_propose(sglbase, s):
                new_cands.append(cand)

        scored = score_all(sglbase, new_cands)

        frontier = topk(scored, BEAM_SIZE)
        for s in frontier:
            print(s)
            ts.append(time.perf_counter() - t_start)

    print(f"TIMING_RESULT|{min(ts)},{max(ts)}")
    # return ts, time.perf_counter() - t_start


@sgl.function
def tot_futures(s):
    sglbase = s
    t_start = time.perf_counter()
    ts = []

    frontier = [INITIAL_STATE]
    for i in range(N_STEPS):
        new_cands_futs = []
        for s in frontier:
            new_cands_futs.append(get_gpt_propose(sglbase, s))

        scored_futs = []
        for cands_fut in new_cands_futs:
            for cand in parse_propose(cands_fut["ret"]):
                score_fut = get_gpt_score(sglbase, cand)
                scored_futs.append((cand, score_fut))

        scored = []
        for cand, score_fut in scored_futs:
            scored.append((cand, parse_score(score_fut["ret"])))

        frontier = topk(scored, BEAM_SIZE)
        for s in frontier:
            print(s)
            ts.append(time.perf_counter() - t_start)

    print(f"TIMING_RESULT|{min(ts)},{max(ts)}")
    # return ts, time.perf_counter() - t_start
