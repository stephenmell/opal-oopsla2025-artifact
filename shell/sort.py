import os
import sys

K = int(os.getenv("TOP_K"))

## Read all input lines
lines = sys.stdin.readlines()

mapped_lines = [(" ".join(line.rstrip().split(" ")[1:]), float(line.split(" ")[0])) 
                for line in lines]
# print("Pre-sort", file=sys.stderr)
# print(mapped_lines, file=sys.stderr)
sorted_lines = sorted(mapped_lines, key = lambda p: (p[1], p[0]), reverse=True)
# print("Sorted", file=sys.stderr)
# print(sorted_lines, file=sys.stderr)
output = [p[0] for p in sorted_lines[0:K]]
for line in output:
    print(line, flush=True)
