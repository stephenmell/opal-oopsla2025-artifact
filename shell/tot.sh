#!/bin/bash

MAX_STEPS=4
export TOP_K=5
FRONT=front.txt
TEMP_FRONT=temp_front.txt
INIT="4 5 6 10"

## TODO: Modify the following to make this consistent with the other implementations
##   (1) $INIT
##   (2) expand.sh
##   (3) prompt of rank_all function here
##   (4) the second version that ranks separately needs to be different

echo "$INIT" > "$FRONT"

## Streaming output implementation
rank_all () {

    python3 tot_gpt_call_rank.py "Rank all cities that follow in terms of population. Only print the cities, one in each line and nothing else. Cities: $(cat $TEMP_FRONT)"
}

## This does both sort and top_k
pure () {
    python3 sort.py
}

pure2 () {
    grep "|" # Only keep the lines that have proposals
}

VAR=0  

while [ "$VAR" -lt "$MAX_STEPS" ]
do
    # echo "Iteration number: $VAR"

    ## PaSh only gets parallelism here
    cat "$FRONT" | 
        xargs -L 1 ./expand.sh | # Expand
        pure2 | # Downgrading grep to pure here allows for data rebalancing
        cut -d"|" -f 2 | # Only keep the final numbers
        xargs -L 1 ./rank.sh | # Prepend score in front of each candidate
        pure | tee "$TEMP_FRONT"

    # echo "temp Front:"
    mv "$TEMP_FRONT" "$FRONT"

    # cat "$FRONT"
    # Increment VAR by 1
    VAR=$((VAR + 1))
done



