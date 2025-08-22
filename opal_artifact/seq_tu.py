from seq_common import *

import wiki_tools
import json

def do_simple_gpt_tool(
    OPENAI_SYNC, 
    tool_spec : ChatCompletionToolParam,
    messages : typing.Any,
) -> Tuple[str, IList[str]]:
    stream = OPENAI_SYNC.chat.completions.create(
        model="gpt-3.5-turbo",
        messages = messages,
        stream=True,
        temperature = 0.0,
        tools=(tool_spec,),
        tool_choice="auto",
    )

    calls : Dict[int, List[str]] = {}
    content = ""

    for chunk in stream:
        delta = chunk.choices[0].delta
        if delta.content is not None:
            content += delta.content
        if delta.tool_calls is not None:
            for call in delta.tool_calls:
                if call.index not in calls:
                    calls[call.index] = ["", "", ""]
                call_vals = calls[call.index]

                if call.id is not None:
                    call_vals[0] += call.id
                
                if call.function is not None:
                    if call.function.name is not None:
                        call_vals[1] += call.function.name

                    if call.function.arguments is not None:
                        call_vals[2] += call.function.arguments

    return content, tuple(p[2] for p in calls.values())

wiki_tool_spec = {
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

def do_tool(WIKI_BASE_URL, js : str):
    j = json.loads(js)
    return asyncio.run(wiki_tools.wiki_quicklookup(WIKI_BASE_URL, j["topic"]))

def main(OPENAI_SYNC, WIKI_BASE_URL):
    t_start = time.perf_counter()
    ts = []

    for fact in [
        "Maternal fluoxetine use contributes to autism.",
        "Lyon is the capital of France.",
        "Linux is the best operating system.",
        "There is a unique complete ordered field.",
        "Programmers struggle to write parallel code.",
    ]:
        conv = (
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"You are a rigorous fact checker. First, explain your reasoning to me of why the fact is or is not true. Then, check *mutiple* key facts in your reasoning with Wikipedia. Is the following true? {fact}"},
        )

        while True:
            resp, tool_calls = do_simple_gpt_tool(OPENAI_SYNC, wiki_tool_spec, conv) # type: ignore
            print(resp)
            ts.append(time.perf_counter() - t_start)

            conv += (ChatCompletionAssistantMessageParam(
                role = "assistant",
                content = resp,
            ),)

            for call in tool_calls:
                result = do_tool(WIKI_BASE_URL, call)
                conv += ({
                    "role": "system",
                    "content": "Tool result: " + result,
                },)
            
            if len(tool_calls) == 0:
                break

    return min(ts), max(ts)

if __name__ == "__main__":
    t_min, t_max = main(OpenAI(), "https://en.wikipedia.org")
    print(f"{t_min:0.3f}, {t_max:0.3f}")