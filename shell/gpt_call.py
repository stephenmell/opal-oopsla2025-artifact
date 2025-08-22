from argparse import ArgumentParser
import requests
import json
import os

# Replace with your OpenAI API key
api_key = os.getenv("GPT_KEY")
gpt_endpoint = os.getenv("GPT_ENDPOINT")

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

def main():
    args = parse_args()
    prompt = args.prompt

    data = {
        "model": "gpt-3.5-turbo",
        "messages": 
            [
                {'role': 'system', 'content': 'You are ChatGPT, a large language model trained by OpenAI, based on the GPT-3.5 architecture. Knowledge cutoff: 2021-09 Current date: 2024-10-01'},
                {"role": "user", "content": prompt}
            ],
        "stream": True,  # Enable streaming
        "temperature": 0 # Less nondeterminism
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

if __name__ == '__main__':
    main()

