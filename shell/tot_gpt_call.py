from argparse import ArgumentParser
import requests
import json
import os
import sys

# Replace with your OpenAI API key
api_key = os.getenv("GPT_KEY")
gpt_endpoint = os.getenv("GPT_ENDPOINT")
assert gpt_endpoint is not None

headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json"
}

def parse_args():
    parser = ArgumentParser(description='Run standalone version of GPT call')
    parser.add_argument('prompt', 
                        type=str, 
                        help='prompt to pass to the GPT call')
    args = parser.parse_args()
    return args

BASE_PROMPT = "You are playing a game where, given 4 numbers, the goal is to combine them via arithmetic operations to reach 24. "

def main():
    args = parse_args()
    prompt = args.prompt

    data = {
        "model": "gpt-3.5-turbo",
        "messages": 
            [
                {"role": "system", "content": BASE_PROMPT + "Each time the user gives a list of numbers, propose different actions that could be taken two combine two of them. With each proposed action, also give the numbers remaining afterward."},
                {"role": "user", "content": "2 8 8 14"},
                {"role": "assistant", "content": """2 + 8 = 10 | 8 10 14
8 / 2 = 4 | 4 8 14
14 + 2 = 16 | 8 8 16
2 * 8 = 16 | 8 14 16
8 - 2 = 6 | 6 8 14
14 - 8 = 6 | 2 6 8
14 /  2 = 7 | 7 8 8
14 - 2 = 12 | 8 8 12"""},
                {"role": "user", "content": "3 7"},
                {"role": "assistant", "content": """4 + 8 = 12 | 12
8 / 4 = 2 | 2
8 - 4 = 4 | 4
8 + 4 = 12 | 12
8 * 4 = 24 | 24
4 - 8 = -4 | -4
4 / 8 = 0.5 | 0.5
4 * 8 = 24 | 24"""},
                {"role": "user", "content": prompt},
            ],
        "stream": True,  # Enable streaming
        "temperature": 0.0 # Less nondeterminism
    }

    response = requests.post(
        # "http://localhost:5000/v1/chat/completions",
        # "https://api.openai.com/v1/chat/completions",
        f"{gpt_endpoint}/chat/completions",
        headers=headers,
        json=data,
        stream=True
    )

    # print(response)

    try:
        # Read and print the streaming response as it arrives
        for line in response.iter_lines():
            # print(line)
            ## Skip empty lines
            if line == b'':
                continue
            stripped_line = line.decode("utf-8").lstrip("data: ")
            # print(stripped_line)
            if stripped_line != "[DONE]":
                # print("in loop")
                # Parse each line as JSON and extract the content
                    json_response = json.loads(stripped_line)
                    if "choices" in json_response:
                        content = json_response["choices"][0]["delta"].get("content")
                        if content:
                            print(content, end="", flush=True)
        # output = make_gpt_call_stream(name, lambda blank: prompt)("blank")
        # print(output)
        ## Just print a newline
        print("")
    except json.JSONDecodeError:
        print("Error for:", prompt, file=sys.stderr)
        exit(1)
 

if __name__ == '__main__':
    main()

