from argparse import ArgumentParser
import os
import sys

random_token = os.getenv("RANDOM_TOKEN") + '\n'

def parse_args():
    parser = ArgumentParser(description='Separate GPT Call output to text and tool call')
    parser.add_argument('tool_call_file', 
                        type=str, 
                        help='file to save tool calls in')
    args = parser.parse_args()
    return args


def process_input_lines():
    args = parse_args()
    tool_call_file = args.tool_call_file

    tool_call_mode = False

    tool_calls = ""

    buffer = ""

    while True:
        char = sys.stdin.read(1)  # Read one character
        if not char:  # Break if no more input (EOF)
            break

        if tool_call_mode:
            tool_calls += char
        else:
            index = len(buffer)
            assert(index < len(random_token))
            ## Match the prefix of the random token
            if random_token[index] == char:
                buffer += char
                if len(buffer) == len(random_token):
                    tool_call_mode = True
            ## Doesn't match so print the bugger and keep going
            else:
                ## Empty buffer
                if len(buffer) > 0:
                    print(buffer, end='', flush=True)
                    buffer = ""
                print(char, end='', flush=True)
                sys.stdout.flush()

    with open(tool_call_file, "w") as f:
        f.write(tool_calls)

# Call the function (usually if this script is executed directly)
if __name__ == "__main__":
    process_input_lines()
