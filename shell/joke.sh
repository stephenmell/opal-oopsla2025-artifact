#!/bin/bash


## Only perform the call if arguments are not empty
if ! [ "$#" -eq 0 ]; then
    python3 gpt_call.py "Tell me an elaborate joke about $@."    
fi
