from seq_common import *

def get_cities(OPENAI_SYNC) -> List[str]:
    continent = "Oceania"
    resp = gpt_call(OPENAI_SYNC, f"What are 10 cities that are popular tourist destinations in {continent}? Please give a list of the form \"CITY, COUNTRY (EXPLANATION)\", with no bullets, on separate lines, with no blank lines.")
    return resp.split("\n")

def get_excursion(OPENAI_SYNC, dest : str) -> str:
    return gpt_call(OPENAI_SYNC, f"What are ten fun things I can do on vacation in {dest}?")

def main(OPENAI_SYNC):
    t_start = time.perf_counter()
    ts = []
    for city in get_cities(OPENAI_SYNC):
        excursion = get_excursion(OPENAI_SYNC, city)
        print(excursion)
        ts.append(time.perf_counter() - t_start)
    return min(ts), max(ts)

if __name__ == "__main__":
    t_min, t_max = main(OpenAI())
    print(f"{t_min:0.3f}, {t_max:0.3f}")