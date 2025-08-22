#!/usr/bin/env python3

import json
import os
import sys

import requests

# BASE_URL="https://en.wikipedia.org"
# BASE_URL="http://localhost:5000"
BASE_URL=os.getenv("WIKI_ENDPOINT")
assert BASE_URL is not None

random_token = os.getenv("RANDOM_TOKEN")


def main():
    arguments = " ".join(sys.argv[1:])

    # print("All input arguments as a string:", arguments)
    print(wiki_quicklookup(arguments),end=random_token)
    # print(json.dumps(wiki_quicklookup(arguments)))
    

def wiki_search(q):
    url = f"""{BASE_URL}/w/api.php?action=query&format=json&list=search&formatversion=2&srsearch={q}"""
    response = requests.get(url)
    assert(response.status_code == 200)
    resp_json = response.json()
    results = resp_json["query"]["search"]
    return tuple(e["title"] for e in results)

def wiki_summary(article):
    url = f"""{BASE_URL}/api/rest_v1/page/summary/{article}"""
    response = requests.get(url)
    assert(response.status_code == 200)
    resp_json = response.json()
    return resp_json["extract"]

def wiki_quicklookup(q):
    articles = wiki_search(q)

    if len(articles) == 0:
        return "{found_result: false}"
    
    summary = wiki_summary(articles[0])
    return '{"found_result": true, "page": "' + articles[0] + '", "summary": "' + summary + '"}'

if __name__ == '__main__':
    main()
