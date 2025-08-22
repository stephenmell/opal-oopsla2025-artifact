from argparse import ArgumentParser
import sys
import time

START_TIME = time.perf_counter()


def main():
    char = sys.stdin.read(1)  # Read one character
    FIRST_CHAR_TIME = time.perf_counter()

    while True:
        char = sys.stdin.read(8)  # Read one character
        if not char:  # Break if no more input (EOF)
            break
        print(char, end='', flush=True)

    EOF_TIME = time.perf_counter()
    # Calculate elapsed time in milliseconds
    time_to_first_output = (FIRST_CHAR_TIME - START_TIME)
    time_to_eof = (EOF_TIME - START_TIME)
    print("Time in seconds (latency, total):", file=sys.stderr)
    print(f"{time_to_first_output:.3f}, {time_to_eof:.3f}", file=sys.stderr)


if __name__ == "__main__":
    main()
