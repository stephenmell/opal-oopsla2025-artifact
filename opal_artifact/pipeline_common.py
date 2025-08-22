import os
import subprocess
import time

BASE_PATH = os.path.join(os.path.dirname(__file__), "..")

BENCHMARKS = (
    "cityexcursions",
    "texttospeech",
    "factcheck",
    "treeofthoughts",
    "jsondec",
)
APPROACHES = (
    "python",
    "bash",
    "pash",
    "sglang_verbatim",
    "sglang_futures",
    "opal_cbv",
    "opal",
    "manual",
)
TRIALS = (
    0,
    1,
    2,
)
# TRIALS = (0,)

OUTPUT_PATH_TEMPLATE = lambda benchmark, approach, trial: os.path.join(
    BASE_PATH, f"results/{benchmark}_{approach}_{trial}.json"
)


def run_shell_program_with_external_timing(cwd, env, cmd):
    print("Running:")
    print(" ", cmd)
    print(" ", cwd)
    print(" ", env)
    full_env = os.environ.copy()
    full_env.update(env)
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, cwd=cwd, env=full_env)
    START_TIME = time.perf_counter()

    assert proc.stdout is not None
    char = proc.stdout.read(1)  # Read one character
    FIRST_CHAR_TIME = time.perf_counter()
    LAST_CHAR_TIME = time.perf_counter()

    while True:
        char = proc.stdout.read(1)  # Read one character
        if not char:  # Break if no more input (EOF)
            break
        # print(char, end='', flush=True)
        LAST_CHAR_TIME = time.perf_counter()

    EOF_TIME = time.perf_counter()
    # Calculate elapsed time in milliseconds
    time_to_first_output = FIRST_CHAR_TIME - START_TIME
    time_to_last = LAST_CHAR_TIME - START_TIME
    # print("Time in seconds (latency, total):", file=sys.stderr)
    # print(f"{time_to_first_output:.3f}, {time_to_eof:.3f}", file=sys.stderr)
    return time_to_first_output, time_to_last


def run_shell_program_with_internal_timing(cwd, env, cmd):
    print("Running:")
    print(" ", cmd)
    print(" ", cwd)
    print(" ", env)
    full_env = os.environ.copy()
    full_env.update(env)
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, cwd=cwd, env=full_env)
    assert proc.stdout is not None
    res = proc.stdout.read().decode("utf-8")
    print(res)
    last_line = res.split("\n")[-2]
    empty, last_line_clean = last_line.split("TIMING_RESULT|")
    assert len(empty) == 0
    min_str, max_str = last_line_clean.split(",")
    return float(min_str), float(max_str)
