import json

SQUASHED = """{
  "id": "chatcmpl-BbxdppS58dvaIwSIgR9z8UW3ib3Bp",
  "object": "chat.completion",
  "created": 1748387097,
  "model": "gpt-4o-mini-2024-07-18",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "foobar",
        "refusal": null,
        "annotations": []
      },
      "logprobs": null,
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 11,
    "completion_tokens": 1,
    "total_tokens": 12,
    "prompt_tokens_details": {
      "cached_tokens": 0,
      "audio_tokens": 0
    },
    "completion_tokens_details": {
      "reasoning_tokens": 0,
      "audio_tokens": 0,
      "accepted_prediction_tokens": 0,
      "rejected_prediction_tokens": 0
    }
  },
  "service_tier": "default",
  "system_fingerprint": "fp_62a23a81ef"
}"""

NONSQUASHED = """data: {"id":"chatcmpl-BbxeeSb6fXOuunOcZPdfoEB5TCYPK","object":"chat.completion.chunk","created":1748387148,"model":"gpt-4o-mini-2024-07-18","service_tier":"default","system_fingerprint":"fp_34a54ae93c","choices":[{"index":0,"delta":{"role":"assistant","content":"","refusal":null},"logprobs":null,"finish_reason":null}]}

data: {"id":"chatcmpl-BbxeeSb6fXOuunOcZPdfoEB5TCYPK","object":"chat.completion.chunk","created":1748387148,"model":"gpt-4o-mini-2024-07-18","service_tier":"default","system_fingerprint":"fp_34a54ae93c","choices":[{"index":0,"delta":{"content":"foobar"},"logprobs":null,"finish_reason":null}]}

data: {"id":"chatcmpl-BbxeeSb6fXOuunOcZPdfoEB5TCYPK","object":"chat.completion.chunk","created":1748387148,"model":"gpt-4o-mini-2024-07-18","service_tier":"default","system_fingerprint":"fp_34a54ae93c","choices":[{"index":0,"delta":{},"logprobs":null,"finish_reason":"stop"}]}

data: [DONE]"""

NONSQUASHED_SPLIT = ["""data: {"id":"chatcmpl-BbxeeSb6fXOuunOcZPdfoEB5TCYPK","object":"chat.completion.chunk","created":1748387148,"model":"gpt-4o-mini-2024-07-18","service_tier":"default","system_fingerprint":"fp_34a54ae93c","choices":[{"index":0,"delta":{"role":"assistant","content":"","refusal":null},"logprobs":null,"finish_reason":null}]}

""",
"""data: {"id":"chatcmpl-BbxeeSb6fXOuunOcZPdfoEB5TCYPK","object":"chat.completion.chunk","created":1748387148,"model":"gpt-4o-mini-2024-07-18","service_tier":"default","system_fingerprint":"fp_34a54ae93c","choices":[{"index":0,"delta":{"content":"foobar"},"logprobs":null,"finish_reason":null}]}

""",
"""data: {"id":"chatcmpl-BbxeeSb6fXOuunOcZPdfoEB5TCYPK","object":"chat.completion.chunk","created":1748387148,"model":"gpt-4o-mini-2024-07-18","service_tier":"default","system_fingerprint":"fp_34a54ae93c","choices":[{"index":0,"delta":{},"logprobs":null,"finish_reason":"stop"}]}

""",
"""data: [DONE]""",
]

def squash(chunks):
    cjs = []
    for i, chunk in enumerate(chunks):
        if chunk.endswith("\n\n"):
            chunk = chunk[:-2]
        
        assert chunk.startswith("data: ")
        chunk = chunk[6:]
        if chunk == "[DONE]":
            assert i == len(chunks) - 1
        else:
            cjs.append(json.loads(chunk))
    
    ret = {}

    for s in {"id", "created", "model", "service_tier", "system_fingerprint"}:
        ret[s] = cjs[0][s]
    
    ret["object"] = "chat.completion"
    assert cjs[0]["object"] == "chat.completion.chunk"

    content = ""
    for cj in cjs:
        if "content" in cj["choices"][0]["delta"]:
            content += cj["choices"][0]["delta"]["content"]
        # "choices":[{"index":0,"delta":{"content":"foobar"},"logprobs":null,"finish_reason":null}

    ret["choices"] = [
        {
            "index": 0,
            "message": {
                "role": "assistant",
                "content": content,
                "refusal": None,
                "annotations": []
            },
            "logprobs": None,
            "finish_reason": "stop"
        }
    ]
    ret["usage"] = {
        "prompt_tokens": -1,
        "completion_tokens": -1,
        "total_tokens": -1,
        "prompt_tokens_details": {
            "cached_tokens": 0,
            "audio_tokens": 0
        },
        "completion_tokens_details": {
            "reasoning_tokens": 0,
            "audio_tokens": 0,
            "accepted_prediction_tokens": 0,
            "rejected_prediction_tokens": 0
        }
    }
    return ret

r = squash(NONSQUASHED_SPLIT)
print(r)
r2 = json.loads(SQUASHED)
print(r2)
for k in r2:
    print(k)
    print("\t", r[k])
    print("\t", r2[k])
    print("\t", r[k] == r2[k])