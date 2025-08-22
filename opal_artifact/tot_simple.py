from env import *
from env_openai import *

def check_cached_tokens(chunk : ChatCompletionChunk):
    if chunk is not None:
        if chunk.usage is not None:
            if chunk.usage.prompt_tokens_details is not None:
                assert False, chunk.usage.prompt_tokens_details.cached_tokens
                print("CACHED PROMPT:", chunk.usage.prompt_tokens_details.cached_tokens)


MODEL_NAME = "gpt-3.5-turbo"
# MODEL_NAME = "gpt-4o-mini"
# MODEL_NAME = "gpt-4.1"

BASE_PROMPT = "You are playing a game where, given 4 numbers, the goal is to combine them via arithmetic operations to reach 24. "
async def gpt_propose(OPENAI_ASYNC, state : str):
    # print("GPT_PROPOSE", state)
    stream = await OPENAI_ASYNC.chat.completions.create(
        model=MODEL_NAME,
        temperature = 0.0,
        stream=True,
        messages=[
        {"role": "system", "content": BASE_PROMPT + "Each time the user gives a list of numbers, propose different actions that could be taken two combine two of them. With each proposed action, also give the numbers remaining afterward."},
        {"role": "user", "content": "2 8 8 14"},
        {"role": "assistant", "content": """2 + 8 = 10 | 8 10 14
8 / 2 = 4 | 4 8 14
14 + 2 = 16 | 8 8 16
2 * 8 = 16 | 8 14 16
8 - 2 = 6 | 6 8 14
14 - 8 = 6 | 2 6 8
14 /  2 = 7 | 7 8 8
14 - 2 = 12 | 8 8 12"""},
        {"role": "user", "content": "3 7"},
        {"role": "assistant", "content": """4 + 8 = 12 | 12
8 / 4 = 2 | 2
8 - 4 = 4 | 4
8 + 4 = 12 | 12
8 * 4 = 24 | 24
4 - 8 = -4 | -4
4 / 8 = 0.5 | 0.5
4 * 8 = 24 | 24"""},
        {"role": "user", "content": state},
    ])
    cur = ""
    outs = []
    async for chunk in stream:
        check_cached_tokens(chunk)
        content = chunk.choices[0].delta.content

        if content is not None:
            # print("\n", ident, ">>", repr(content))
            for c in content:
                if c == "\n":
                    r = _split_propose_output(cur)
                    if r is not None:
                        yield r
                        outs.append(r)
                    cur = ""
                else:
                    cur += c
    r = _split_propose_output(cur)
    if r is not None:
        yield r
        outs.append(r)
    print("GPT_PROPOSE:", state, outs)

def _split_propose_output(cur):
    pieces = cur.split(" | ")
    if len(pieces) == 2:
        return pieces[1]
    return None

async def gpt_score(OPENAI_ASYNC, state : str):
    # print("GPT_SCORE", state)
    stream = await OPENAI_ASYNC.chat.completions.create(
        model=MODEL_NAME,
        temperature = 0.0,
        stream = True,
        messages=[
        {"role": "system", "content": BASE_PROMPT + "Each time the user gives a list of numbers, evaluate whether given numbers can reach 24. End your response with sure/likely/impossible on a new line."},
        {"role": "user", "content": "10 14"},
        {"role": "assistant", "content": """10 + 14 = 24
sure"""},
        {"role": "user", "content": "11 12"},
        {"role": "assistant", "content": """11 + 12 = 23
12 - 11 = 1
11 * 12 = 132
11 / 12 = 0.91
impossible"""},
        {"role": "user", "content": "4 4 10"},
        {"role": "assistant", "content": """4 + 4 + 10 = 8 + 10 = 18
4 * 10 - 4 = 40 - 4 = 36
(10 - 4) * 4 = 6 * 4 = 24
sure"""},
        {"role": "user", "content": "4 9 11"},
        {"role": "assistant", "content": """9 + 11 + 4 = 20 + 4 = 24
sure"""},
        {"role": "user", "content": "5 7 8"},
        {"role": "assistant", "content": """5 + 7 + 8 = 12 + 8 = 20
(8 - 5) * 7 = 3 * 7 = 21
I cannot obtain 24 now, but numbers are within a reasonable range
likely"""},
        {"role": "user", "content": "5 6 6"},
        {"role": "assistant", "content": """5 + 6 + 6 = 17
(6 - 5) * 6 = 1 * 6 = 6
I cannot obtain 24 now, but numbers are within a reasonable range
likely"""},
        {"role": "user", "content": "10 10 11"},
        {"role": "assistant", "content": """10 + 10 + 11 = 31
(11 - 10) * 10 = 10
10 10 10 are all too big
impossible"""},
        {"role": "user", "content": "1 3 3"},
        {"role": "assistant", "content": """1 * 3 * 3 = 9
(1 + 3) * 3 = 12
1 3 3 are all too small
impossible"""},
        {"role": "user", "content": state},
    ])

    content = ""
    async for chunk in stream:
        check_cached_tokens(chunk)
        chunk_content = chunk.choices[0].delta.content
        if chunk_content is not None:
            content += chunk_content
            
    res = content.split("\n")[-1].lower()
    print("GPT_SCORE:", state, res)
    if res == "sure": return 20
    elif res == "likely": return 1
    elif res == "impossible": return 0.001
    else: return -1

N_STEPS = 4
INITIAL_STATE = "4 5 6 10"
BEAM_SIZE = 5

if __name__ == "__main__":
    async def main():
        print(await gpt_score(INITIAL_STATE))
        async for proposal in gpt_propose(INITIAL_STATE):
            print(proposal)

    asyncio.run(main())