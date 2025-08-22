from env import *
import aiohttp

# BASE_URL = "https://en.wikipedia.org"
# BASE_URL = "http://localhost:5000"

async def wiki_search(BASE_URL, q : str) -> Tuple[str, ...]:
    url = f"""{BASE_URL}/w/api.php?action=query&format=json&list=search&formatversion=2&srsearch={q}"""
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            resp_json = await resp.json()
    results = resp_json["query"]["search"]

    return tuple(e["title"] for e in results)

async def wiki_summary(BASE_URL, article : str) -> str:
    url = f"""{BASE_URL}/api/rest_v1/page/summary/{article}"""
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            resp_json = await resp.json()
    return resp_json["extract"]

async def wiki_quicklookup(BASE_URL, q : str) -> str:
    articles = await wiki_search(BASE_URL, q)

    if len(articles) == 0:
        return "{found_result: false}"
    
    summary = await wiki_summary(BASE_URL, articles[0])
    return '{"found_result": true, "page": "' + articles[0] + '", "summary": "' + summary + '"}'
