#!/bin/bash

## Re: performance, check gpt_tool_call.py and ./perform_tool_call

###
### This is just the initialization of all different files (takes minimal time)
###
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

##
## The main function that performs the tool use
##
fact_check () {
    LOCAL_CONV_FILE="$1"
    ## Perform the first GPT call to get results and tools calls
    python3 gpt_tool_call.py "$LOCAL_CONV_FILE" "$TOOL_CALL_FILE"

    ## Debugging call
    # echo "tool calls:"
    # cat "$TOOL_CALL_FILE"

    ## Exit when there are no more requested tool calls
    while [ -s "$TOOL_CALL_FILE" ]; do
        ## Perform tool calls
        cat "$TOOL_CALL_FILE" | 
            xargs -L 1 ./perform_tool_call.py > "$TOOL_CALL_RESULTS" 2> /dev/null 
        
        # echo "tool call results:"
        # cat $TOOL_CALL_RESULTS

        ## Append tool call results to the conversation file
        python3 append_tool_call_results.py "$LOCAL_CONV_FILE" "$TOOL_CALL_RESULTS"

        # echo "debug"
        # cat $LOCAL_CONV_FILE

        ## Perform another GPT Call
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
    fact_check "$CONV_FILE"
done
