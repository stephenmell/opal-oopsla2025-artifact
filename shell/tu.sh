#!/bin/bash

FACT="Maternal fluoxetine use contributes to autism."
PROMPT="$FACT"
CONV_FILE="conv_file0.txt"
python3 init_conv_file.py "$CONV_FILE" "$PROMPT"

FACT="Lyon is the capital of France."
PROMPT="$FACT"
CONV_FILE="conv_file1.txt"
python3 init_conv_file.py "$CONV_FILE" "$PROMPT"

FACT="Linux is the best operating system."
PROMPT="$FACT"
CONV_FILE="conv_file2.txt"
python3 init_conv_file.py "$CONV_FILE" "$PROMPT"
        
FACT="There is a unique complete ordered field."
PROMPT="$FACT"
CONV_FILE="conv_file3.txt"
python3 init_conv_file.py "$CONV_FILE" "$PROMPT"

FACT="Programmers struggle to write parallel code."
PROMPT="$FACT"
CONV_FILE="conv_file4.txt"
python3 init_conv_file.py "$CONV_FILE" "$PROMPT"

export RANDOM_TOKEN=24624183436108
# echo "Random token: $RANDOM_TOKEN"

fact_check () {
    LOCAL_CONV_FILE="$1"
    python3 gpt_tool_call.py "$LOCAL_CONV_FILE" "$TOOL_CALL_FILE"

    echo "tool calls:"
    cat "$TOOL_CALL_FILE"

    while [ -s "$TOOL_CALL_FILE" ]; do
        # Perform some action here
        # echo "File is not empty. Processing..."

        ## Perform tool calls
        ## Hide some unneccessary tool call errors
        cat "$TOOL_CALL_FILE" | 
            xargs -L 1 ./perform_tool_call.py > "$TOOL_CALL_RESULTS" 2> /dev/null 
        
        echo "tool call results:"
        cat $TOOL_CALL_RESULTS

        python3 append_tool_call_results.py "$LOCAL_CONV_FILE" "$TOOL_CALL_RESULTS"

        echo "debug"
        cat $LOCAL_CONV_FILE

        python3 gpt_tool_call.py "$LOCAL_CONV_FILE" "$TOOL_CALL_FILE"

        echo "tool calls:"
        cat "$TOOL_CALL_FILE"
    done
}

for i in {0..4}; do
    CONV_FILE="conv_file$i.txt"
    TOOL_CALL_FILE="tool_call_file$i.txt"
    TOOL_CALL_RESULTS="tool_call_results$i.txt"
    NEW_CONV_FILE="new_conv_file$i.txt"
    # echo "conv_file$i.txt"
    # cat "conv_file$i.txt"
    fact_check "$CONV_FILE" > "output$i.txt"
done

for i in {0..4}; do
    cat "output$i.txt"
done

echo done
