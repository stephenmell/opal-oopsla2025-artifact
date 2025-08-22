from seq_common import *
import tot_simple

async def propose(OPENAI_ASYNC, s : str) -> List[str]:
    ret = []
    async for s2 in tot_simple.gpt_propose(OPENAI_ASYNC, s):
        ret.append(s2)
    return ret

def score_all(OPENAI_ASYNC, cands : List[str]) -> List[Tuple[str, float]]:
    ret = []
    for cand in cands:
        score = asyncio.run(tot_simple.gpt_score(OPENAI_ASYNC, cand))
        ret.append((cand, score))
    return ret

def topk(l : List[Tuple[str, float]], k : int) -> List[str]:
    s = sorted(l, key = lambda p: (p[1], p[0]), reverse=True)
    ret = [p[0] for p in s[0:k]]
    return ret

def main(OPENAI_ASYNC):
    t_start = time.perf_counter()
    ts = []

    frontier = [tot_simple.INITIAL_STATE]
    for i in range(tot_simple.N_STEPS):
        new_cands = []
        for s in frontier:
            for cand in asyncio.run(propose(OPENAI_ASYNC, s)):
                new_cands.append(cand)
        
        scored = score_all(OPENAI_ASYNC, new_cands)

        frontier = topk(scored, tot_simple.BEAM_SIZE)
        for s in frontier:
            print(s)
            ts.append(time.perf_counter() - t_start)

    return min(ts), max(ts)

if __name__ == "__main__":
    t_min, t_max = main(AsyncOpenAI())
    print(f"{t_min:0.3f}, {t_max:0.3f}")