#!/bin/bash

export PAR=8
PASH_FLAGS="-w $PAR"


OUTPUT_DIR=./outputs
mkdir -p "$OUTPUT_DIR"

run_bash_pash () {
    for i in {0..2}; do
        echo "Running $BENCH for the $i-th time"
        TRACE_FILE="$DET_TRACE-$i.json"
        echo "|-- Running determinizer server with $TRACE_FILE"
        ../openai_determinizer/run.sh REPLAY "../openai_determinizer/recordings/$TRACE_FILE" 5000 1>"$OUTPUT_DIR/$BENCH.determinzer.log" 2>&1 &
        SERVER_PID=$!
        # echo "|---- determinizer started with PID: $SERVER_PID"
        ## Not sure if that is enough of a wait
        sleep 5

        echo "|-- Running $BENCH" 
        # echo "|---- with bash"
        # bash "$BENCH.sh" | python3 monitor_time.py > "$OUTPUT_DIR/$BENCH.seq.$i.out"

        echo "|---- with PaSh $PASH_FLAGS"
        $PASH_TOP/pa.sh --r_split --dgsh_tee $PASH_FLAGS "$BENCH.sh" | python3 monitor_time.py > "$OUTPUT_DIR/$BENCH.par.$i.out"


        # Get all child PIDs in the process subtree
        CHILD_PIDS=$(pstree -p $SERVER_PID | grep -oP '\(\d+\)' | grep -oP '\d+')

        # Kill all child processes
        for pid in $CHILD_PIDS; do
            kill -9 $pid
        done

        # Kill the parent process itself
        kill -9 $SERVER_PID 1>&2 2> /dev/null
        # echo "Parent process $SERVER_PID and all its children have been forcefully terminated."
        # echo "|-- Determinizer has been terminated."
        sleep 3
    done
}

# PASH_FLAGS="-w 8"
# BENCH=nested
# DET_TRACE="me"
# run_bash_pash

PASH_FLAGS="-w 8"
BENCH=tot
DET_TRACE="stot"
run_bash_pash

# PASH_FLAGS="-w 8"
# BENCH="simple-shell"
# DET_TRACE="shell"
# run_bash_pash

# PASH_FLAGS="-w 8 --parallel_pipelines"
# BENCH=tu
# DET_TRACE="tu"
# run_bash_pash

# PASH_FLAGS="-w 8 --parallel_pipelines"
# BENCH="tu-streaming"
# DET_TRACE="tu"
# run_bash_pash
