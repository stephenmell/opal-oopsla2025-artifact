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

def get_score(res):
    if res == "sure": return 20
    elif res == "likely": return 1
    elif res == "impossible": return 0.001
    else: return -1


BASE_PROMPT = "You are playing a game where, given 4 numbers, the goal is to combine them via arithmetic operations to reach 24. "

def main():
    args = parse_args()
    prompt = args.prompt

    data = {
        "model": "gpt-3.5-turbo",
        "messages": 
            [
                {"role": "system", "content": BASE_PROMPT + "Each time the user gives a list of numbers, evaluate whether given numbers can reach 24. End your response with sure/likely/impossible on a new line."},
                {"role": "user", "content": "10 14"},
                {"role": "assistant", "content": """10 + 14 = 24
sure"""},
                {"role": "user", "content": "11 12"},
                {"role": "assistant", "content": """11 + 12 = 23
12 - 11 = 1
11 * 12 = 132
11 / 12 = 0.91
impossible"""},
                {"role": "user", "content": "4 4 10"},
                {"role": "assistant", "content": """4 + 4 + 10 = 8 + 10 = 18
4 * 10 - 4 = 40 - 4 = 36
(10 - 4) * 4 = 6 * 4 = 24
sure"""},
                {"role": "user", "content": "4 9 11"},
                {"role": "assistant", "content": """9 + 11 + 4 = 20 + 4 = 24
sure"""},
                {"role": "user", "content": "5 7 8"},
                {"role": "assistant", "content": """5 + 7 + 8 = 12 + 8 = 20
(8 - 5) * 7 = 3 * 7 = 21
I cannot obtain 24 now, but numbers are within a reasonable range
likely"""},
                {"role": "user", "content": "5 6 6"},
                {"role": "assistant", "content": """5 + 6 + 6 = 17
(6 - 5) * 6 = 1 * 6 = 6
I cannot obtain 24 now, but numbers are within a reasonable range
likely"""},
                {"role": "user", "content": "10 10 11"},
                {"role": "assistant", "content": """10 + 10 + 11 = 31
(11 - 10) * 10 = 10
10 10 10 are all too big
impossible"""},
                {"role": "user", "content": "1 3 3"},
                {"role": "assistant", "content": """1 * 3 * 3 = 9
(1 + 3) * 3 = 12
1 3 3 are all too small
impossible"""},
                {"role": "user", "content": prompt},
            ],
        "stream": True,  # Enable streaming
        "temperature": 0.0 # Less nondeterminism
    }

    assert gpt_endpoint is not None
    response = requests.post(
        # "http://localhost:5000/v1/chat/completions",
        # "https://api.openai.com/v1/chat/completions",
        f"{gpt_endpoint}/chat/completions",
        headers=headers,
        json=data,
        stream=True
    )

    # print(response)

    output = ""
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
                    output += content
                    # print(content, end="", flush=True)
    # output = make_gpt_call_stream(name, lambda blank: prompt)("blank")
    # print(output)
    relevant_output = output.split("\n")[-1].lower()
    # print("Line:", prompt, relevant_output, file=sys.stderr)
    score = get_score(relevant_output)
    # print("ugugugugu")
    print(f"{score} {prompt}")
    ## Just print a newline
    # print("")

if __name__ == '__main__':
    main()

