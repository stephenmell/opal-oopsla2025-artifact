import sys
import os
sys.path.append(os.path.dirname(__file__))

import concurrent.futures
from flask import Flask, request as flask_request
import flask
import time
import requests
import json
import jsonstream
from filelock import FileLock
from exp_common import *
from torch import Tensor
from transformers import AutoModelForCausalLM, AutoTokenizer  # type: ignore
import torch
import torch.nn.functional as F
from autobatcher import Autobatcher, AutobatcherThreaded, dynamic_with
from torch.nn.utils.rnn import pad_sequence, unpad_sequence

app = Flask(__name__)


dev = "cpu"
model_name = "EleutherAI/gpt-neo-125M"
# model_name = "EleutherAI/gpt-neo-1.3B"
# model_name = "EleutherAI/gpt-neo-2.7B"
vocab_size = 50257
pad_token = 50256
n_samples = 5
max_seq_len = 40
TEMP = 0.001


def _llm_worker(batch_tuple : Tuple[Tensor, ...]) -> Tuple[Tensor, ...]:
    print("========")
    for t in batch_tuple:
        print("    ", t.shape)
    batch = pad_sequence([t.squeeze(0) for t in batch_tuple], batch_first = True, padding_value = pad_token)
    outputs = _model(batch) # type: ignore
    lengths = torch.as_tensor([t.shape[1] for t in batch_tuple])
    logits_unpadded = unpad_sequence(outputs.logits, lengths, batch_first = True) # type: ignore
    # logits = outputs.logits[:, -1, :] # type: ignore
    final_logits = tuple(t[-1, :].unsqueeze(0) for t in logits_unpadded)
    return final_logits
    # return tuple(final_logits[i:i+1] for i in range(logits.shape[0])) # type: ignore

_autobatcher_context, _llm_method = dynamic_with(AutobatcherThreaded(_llm_worker))
_model = cast(AutoModelForCausalLM.from_pretrained(model_name).eval().to(dev)) # type: ignore

def do_sample_logits_det(rng : Tensor, logits : Tensor) -> Tuple[Tensor, Tensor]:
    probs = F.softmax(logits, dim=-1)
    gen = torch.Generator(device = dev)
    gen.set_state(rng)
    res = torch.multinomial(probs, num_samples=1, generator=gen).squeeze(1)
    return gen.get_state(), res

def do_sample_logits_nondet(logits : Tensor) -> Tensor:
    probs = F.softmax(logits, dim=-1)
    res = torch.multinomial(probs, num_samples=1).squeeze(1)
    return res

def do_sample_det(rng : Tensor, tokens : Tensor) -> Tuple[Tensor, Tensor]:
    logits = _llm_method(tokens)
    logits = logits/TEMP
    return do_sample_logits_det(rng, logits)

def do_sample_nondet(tokens : Tensor) -> Tensor:
    logits = _llm_method(tokens)
    logits = logits/TEMP
    return do_sample_logits_nondet(logits)

@app.route('/model', methods = ['POST'])
def serve_model():
    req = flask_request.get_json()
    toks = torch.tensor(req).unsqueeze(0)
    next_tok = do_sample_nondet(toks)
    return (
        [next_tok.item()],
        {"Content-Type": "application/json"},
    )