#!/bin/bash

STATE="$@"

if ! [ "$#" -eq 0 ]; then
    python3 tot_gpt_call_rank.py "$STATE"
fi
