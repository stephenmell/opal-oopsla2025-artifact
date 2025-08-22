from env import *
from env_openai import *
import time

SYSTEM_PROMPT = f"""You are ChatGPT, a large language model trained by OpenAI, based on the GPT-3.5 architecture. Knowledge cutoff: 2021-09 Current date: 2024-10-01"""

def gpt_call(OPENAI_SYNC, prompt : str) -> str:
    stream = OPENAI_SYNC.chat.completions.create(
        model="gpt-3.5-turbo",
        # model="gpt-4",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        stream=True,
        temperature=0.0,
    )
    out = ""

    for chunk in stream:
        content = chunk.choices[0].delta.content
        if content is not None:
            out += content
    return out