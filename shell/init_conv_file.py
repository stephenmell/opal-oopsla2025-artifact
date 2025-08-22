from argparse import ArgumentParser
import json


def parse_args():
    parser = ArgumentParser(description='Run standalone version of GPT call')
    parser.add_argument('message_file', 
                        type=str, 
                        help='message file to pass to the GPT call')
    parser.add_argument('prompt', 
                        type=str, 
                        help='prompt')
    args = parser.parse_args()
    return args



def main():
    args = parse_args()
    message_file = args.message_file
    prompt = args.prompt


    messages = [
        {'role': 'system', 'content': 'You are ChatGPT, a large language model trained by OpenAI, based on the GPT-3.5 architecture. Knowledge cutoff: 2021-09 Current date: 2024-10-01'},
        {"role": "user", "content": f"You are a rigorous fact checker. First, explain your reasoning to me of why the fact is or is not true. Then, check *mutiple* key facts in your reasoning with Wikipedia. Is the following true? {prompt}"}
    ]

    with open(message_file, "w") as f:
        json.dump(messages, f)

if __name__ == "__main__":
    main()