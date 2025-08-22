from seq_common import *
import subprocess

TOPICS = ("dogs", "cats", "cows", "camels", "kangaroos")

def get_joke(OPENAI_SYNC, topic : str) -> str:
    return gpt_call(OPENAI_SYNC, f"Tell me an elaborate joke about {topic}.")

def simple_shell(cmd : str, input : str) -> str:
    proc = subprocess.run([cmd], capture_output=True, input = input.encode())
    return proc.stdout.decode()

def main(OPENAI_SYNC):
    t_start = time.perf_counter()

    jokes = ""
    for topic in TOPICS:
        jokes += get_joke(OPENAI_SYNC, topic)

    pig_latin = simple_shell("./pig_latin.sh", jokes)

    t_l = time.perf_counter()
    print(pig_latin)
    t_end = time.perf_counter()
    
    return t_l - t_start, t_end - t_start

if __name__ == "__main__":
    t_min, t_max = main(OpenAI())
    print(f"{t_min:0.3f}, {t_max:0.3f}")