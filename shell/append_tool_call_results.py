from argparse import ArgumentParser
import json
import os

from openai import OpenAI

random_token = os.getenv("RANDOM_TOKEN")

api_key = os.getenv("GPT_KEY")
gpt_endpoint = os.getenv("GPT_ENDPOINT")
assert gpt_endpoint is not None

client = OpenAI(
  api_key=api_key,  # this is also the default, it can be omitted
  # base_url="http://localhost:5000/v1",
  base_url=gpt_endpoint,
)

tool_spec = {
    "type": "function",
    "function": {
        "name": "wikipedia_quick_lookup",
        "description": "Get a quick summary of a topic from Wikipedia",
        "parameters": {
            "type": "object",
            "properties": {
                "topic": {
                    "type": "string",
                    "description": "The topic for which to get a quick summary from Wikipedia",
                },
            },
            "required": ["topic"],
        },
    },
}


def parse_args():
    parser = ArgumentParser(description='Run standalone version of GPT call')
    parser.add_argument('message_file', 
                        type=str, 
                        help='message file to pass to the GPT call')
    parser.add_argument('output_tool_results', 
                        type=str, 
                        help='file to save tool calls in')
    args = parser.parse_args()
    return args

def main():
    args = parse_args()
    message_file = args.message_file
    output_tool_results = args.output_tool_results

    with open(message_file, "r") as f:
        messages = json.load(f)
        # print(messages)

    with open(output_tool_results, "r") as f:
        output = f.read()

    results = output.split(random_token)
    # print("Results: ", results)
    for result in results[:-1]:
        messages.append({"role": "system", "content": f"Tool result: {result}"})

    with open(message_file, "w") as f:
        json.dump(messages, f)



if __name__ == '__main__':
    main()

