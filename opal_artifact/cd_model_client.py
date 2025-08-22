from env import *

from torch import Tensor
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer  # type: ignore
import aiohttp
import json
import json_stream # type: ignore
import json_stream.base # type: ignore

model_name = "EleutherAI/gpt-neo-125M"
dev = "cpu"
tokenizer = AutoTokenizer.from_pretrained(model_name) # type: ignore
Token = int
Tokens = IList[Token]

def to_toks(s : str) -> Tokens:
    return tokenizer(s, return_tensors="pt").input_ids.to(device=dev).squeeze(0).tolist() # type: ignore

def from_toks(toks : Tokens) -> str:
    return tokenizer.batch_decode(torch.tensor(toks).unsqueeze(0))[0] # type: ignore

async def do_sample(ENDPOINT, x : Tokens) -> Token:
    async with aiohttp.ClientSession() as session:
        async with session.post(ENDPOINT,json=x) as resp:
            resp_json = await resp.json()
            return resp_json[0]

def do_sample_sync(ENDPOINT, x : Tokens) -> Token:
    return asyncio.run(do_sample(ENDPOINT, x))


def is_parseable_prefix(s : str) -> bool:
    bs = s.encode()
    offset = 0
    def i():
        nonlocal offset
        while offset < len(bs):
            yield bs[offset:offset+1]
            offset += 1
    try:
        res = json_stream.load(i(), persistent = True) # type: ignore
        if isinstance(res, json_stream.base.PersistentStreamingJSONObject):
            res.read_all() # type: ignore
    except ValueError as e:
        # print(e)
        if offset != len(bs):
            # print("NOPARSE", s, e)
            return False
    except BaseException as e:
        if offset != len(bs):
            raise e
        # print(e)
    # print("PARSE", s)
    return True

def is_parseable_complete(s : str) -> bool:
    try:
        _res = json.loads(s)
    except ValueError:
        return False
    return True

PROMPT_TOKS = tuple(to_toks("""Q: Timmy has 20 apples and 5 classmates. If Timmy divides the apples evenly between the classmates, how many does each one get?
JSON: {"person": "Timmy", "object": "apple", "recipient": "classmate", "num_objects": 20, "num_recipients": 5}

Q: Alice has 15 dollars and 3 friends. If Alice divides the dollars evenly between the friends, how many does each one get?
JSON:"""))

if __name__ == "__main__":
    async def main():
        toks = list(to_toks("""Q: Timmy has 20 apples and 5 classmates. If Timmy divides the apples evenly between the classmates, how many does each one get?
        JSON: {"person": "Timmy", "object": "apple", "recipient": "classmate", "num_objects": 20, "num_recipients": 5}

        Q: Alice has 15 dollars and 3 friends. If Alice divides the dollars evenly between the friends, how many does each one get?
        JSON:"""))
        for i in range(10):
            tok = await do_sample(tuple(toks))
            toks.append(tok)
            print(from_toks((tok,)))

    asyncio.run(main())