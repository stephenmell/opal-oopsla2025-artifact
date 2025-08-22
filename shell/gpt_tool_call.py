from argparse import ArgumentParser
import json
import os

from openai import OpenAI

random_token = os.getenv("RANDOM_TOKEN")

api_key = os.getenv("GPT_KEY")
gpt_endpoint = os.getenv("GPT_ENDPOINT")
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
    parser.add_argument('output_tool_calls', 
                        type=str, 
                        help='file to save tool calls in')
    args = parser.parse_args()
    return args

def main():
    args = parse_args()
    message_file = args.message_file
    output_tool_calls_file = args.output_tool_calls

    with open(message_file, "r") as f:
        messages = json.load(f)
        # print(messages)

    stream = client.chat.completions.create(
        model='gpt-3.5-turbo',
        messages=messages,
        stream=True,
        temperature=0, # Less nondeterminism
        tools=[tool_spec],
        tool_choice="auto"
    )

    # print(stream)

    output_tool_calls = []
    assistant_output = ""
    function_name = None
    arguments = ""

    for chunk in stream:
        delta = chunk.choices[0].delta
        # print(delta)
        if delta.content is not None:
            print(chunk.choices[0].delta.content, end="",flush=True)
            assistant_output += chunk.choices[0].delta.content
        elif delta.tool_calls is not None:
            tool_calls = delta.tool_calls
            # print("tool:", tool_calls)
            for tool_call in tool_calls:
                func = tool_call.function
                index = tool_call.index
                if index >= len(output_tool_calls):
                    ## Only keeps arguments
                    output_tool_calls.append("")
                if func.name is not None:
                    function_name = func.name
                elif func.arguments is not None:
                    arguments += func.arguments
                    output_tool_calls[index] += func.arguments
                else:
                    print("ERROR:",func)                    
        else:
            if function_name is not None:
                pass
                # output_tool_calls.append((function_name,arguments))
                ## Actually we only want to print the arguments since there is only one function
                # output_tool_calls.append(topic)
            else:
                pass
                # print("Done")
                # print("Error:", delta)

    ## Complete output
    print()

    new_messages = messages + [{"role": "assistant", "content": assistant_output}]
    with open(message_file, "w") as f:
        json.dump(new_messages, f)

    # print("Tool calls:", output_tool_calls)
    with open(output_tool_calls_file, "w") as f:
        ## Print the output calls separated by the token
        if len(output_tool_calls) > 0:
            # print(random_token)
            ## Tool calls:
            for output_tool_call in output_tool_calls:
                # print("Args:", repr(output_tool_call))
                topic = json.loads(output_tool_call)["topic"]
                ## This was for the tuple
                # print(output_tool_call)
                ## This is for the string
                f.write(topic + "\n")




if __name__ == '__main__':
    main()

