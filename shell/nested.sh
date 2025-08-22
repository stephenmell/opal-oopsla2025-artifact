#!/bin/bash

CITIES=10

get_cities () {
    curl -s https://api.openai.com/v1/chat/completions \
        -H "Content-Type: application/json" \
        -H "Authorization: Bearer $GPT_KEY" \
        -d "{
            \"model\": \"gpt-4\",
            \"messages\": [{\"role\": \"user\", \"content\": \"What are $CITIES cities that are popular tourist destinations in Oceania? Please give a list of the form \"CITY, COUNTRY (EXPLANATION)\", with no bullets, on separate lines, with no blank lines.\"}],
            \"max_tokens\": 100
        }" | jq -r '.choices[0].message.content'
}

## Streaming output implementation
get_cities () {
    python3 gpt_call.py "What are $CITIES cities that are popular tourist destinations in Oceania? Please give a list of the form \"CITY, COUNTRY (EXPLANATION)\", with no bullets, on separate lines, with no blank lines."
}


get_cities | xargs -L 1 ./query_city.sh

