from flask import Flask, request as flask_request
import time
import requests
import json
import jsonstream
import os
from filelock import FileLock

OPENAI_KEY = "FIXME"

app = Flask(__name__)

REPLAY = 0
RECORD = 1
if os.environ["A_MODE"] == "REPLAY":
    mode = REPLAY
elif os.environ["A_MODE"] == "RECORD":
    mode = RECORD
else:
    assert False

if "A_PATH" not in os.environ:
    assert False
record_path = os.environ["A_PATH"]

if mode is REPLAY:
    with open(record_path, "r") as replay_file:
        recorded = tuple(jsonstream.load(replay_file))
        for i, (req1, _) in enumerate(recorded):
            print("Loaded req", i, req1)
            for j, (req2, _) in enumerate(recorded):
                if i != j and req1[0] == "gpt":
                    # assert req1 != req2
                    if req1 == req2:
                        print("WARNING, DUPLICATE ENTRY:", req1)
        # print(json.dumps(recorded, indent=4))
        # print(recorded)
elif mode is RECORD:
    record_lock = FileLock(record_path + ".lock")

def handle_req(key, requester):
    t_start = time.perf_counter()
    if mode is REPLAY:
        if key[0] == "gpt" and "stream" not in key[1]:
            key[1]["stream"] = True
            for req, resp in recorded:
                if req == key:
                    times, chunks = zip(*resp)
                    content = squash_gpt_response(chunks)
                    time.sleep(times[-1])
                    def squashed_ret():
                        yield content
                    return squashed_ret()
            assert False, ("squashed", key)
        else:
            for req, resp in recorded:
                if req == key:
                    def generate_replay():
                        for i, (target_time, chunk_str) in enumerate(resp):
                            cur_time = time.perf_counter() - t_start
                            if cur_time < target_time:
                                time.sleep(target_time - cur_time)
                            # print(">>>", i)
                            if chunk_str:
                                yield chunk_str
                    return generate_replay()
            assert False, key
    elif mode is RECORD:
        response = requester()
        resps = []

        def generate_record():
            for i, chunk in enumerate(response.iter_content(chunk_size=None)):
                # print("!!!", i)
                if chunk:
                    t_recv = time.perf_counter()
                    # print(chunk)
                    # print(str(chunk, encoding="utf-8"), end="")
                    chunk_str = str(chunk, encoding="utf-8")
                    yield chunk_str
                    resps.append((t_recv - t_start, chunk_str))
            t_end = time.perf_counter()
            resps.append((t_end - t_start, None))

            with record_lock:
                with open(record_path, "a") as record_file:
                    json.dump((key, resps), record_file)
                    record_file.write('\n')
                print("Recorded:", key)
            
        return generate_record()
    else:
        raise NotImplemented

@app.route('/WAIT_FOR_START', methods = ['GET'])
def wait_for_start():
    def resp():
        if mode is REPLAY:
            yield str(recorded)
        else:
            yield "BLA BLA BLA"
    return (
        resp(),
        {"Content-Type": "text/event-stream; charset=utf-8"},
    )

@app.route('/v1/chat/completions', methods = ['POST'])
def openai_completion():
    req_json = flask_request.get_json()

    for s in {"stream_options", 'frequency_penalty', 'max_tokens', 'n', 'presence_penalty', 'top_p'}: # 'temperature'
        if s in req_json:
            del req_json[s]

    return (
        handle_req(["gpt", req_json], lambda: requests.post(
            "https://api.openai.com/v1/chat/completions",
            stream=True,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {OPENAI_KEY}"},
            json=req_json,
        )),
        {"Content-Type": "text/event-stream; charset=utf-8"},
    )

@app.route('/api/rest_v1/page/summary/<path:article>', methods = ['GET'])
def wiki_summary(article):
    return (
        handle_req(["wiki_summary", article], lambda: requests.get(
            f"https://en.wikipedia.org/api/rest_v1/page/summary/{article}",
            stream=True,
        )),
        {"Content-Type": "application/json; charset=utf-8; profile=\"https://www.mediawiki.org/wiki/Specs/Summary/1.5.0\""},
    )


@app.route('/w/api.php', methods = ['GET'])
def wiki_search():
    assert flask_request.args.get("action") == "query"
    assert flask_request.args.get("format") == "json"
    assert flask_request.args.get("list") == "search"
    assert flask_request.args.get("formatversion") == "2"
    q = flask_request.args.get("srsearch")
    return (
        handle_req(["wiki_search", q], lambda: requests.get(
            f"https://en.wikipedia.org/w/api.php?action=query&format=json&list=search&formatversion=2&srsearch={q}",
            stream=True,
        )),
        {"Content-Type": "application/json; charset=utf-8"},
    )


def squash_gpt_response(raw_chunks):
    all_content = "".join(c for c in raw_chunks if c is not None)
    chunks = all_content.split("\n\n")
    
    cjs = []
    for i, chunk in enumerate(chunks):
        if chunk == "":
            continue

        assert chunk.startswith("data: ")
        chunk = chunk[6:]
        if chunk == "[DONE]":
            pass
        else:
            cjs.append(json.loads(chunk))
    
    ret = {}

    for s in {"id", "created", "model", "service_tier", "system_fingerprint"}:
        if s in cjs[0]:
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
    return json.dumps(ret)
