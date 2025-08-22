from pipeline_common import *
import json
import statistics

def mean_safe(l):
    return f"{statistics.mean(l):0.2f}" if len(l) > 0 else "---"

def stdev_safe(l):
    return f"{statistics.stdev(l):0.2f}" if len(l) > 1 else f"0.00" if len(l) > 0 else "---"

d = {}
for benchmark in BENCHMARKS:
    for approach in APPROACHES:
        latencies = []
        running = []
        for trial in TRIALS:
            output_path = OUTPUT_PATH_TEMPLATE(benchmark, approach, trial)

            if os.path.exists(output_path):
                with open(output_path, "r") as f:
                    r = json.load(f)
                    latencies.append(r[0])
                    running.append(r[1])
        
        d[benchmark, approach] = {
            "latency_mean": mean_safe(latencies),
            "latency_stdev": stdev_safe(latencies),
            "running_mean": mean_safe(running),
            "running_stdev": stdev_safe(running),
        }

def make_plot(l_or_r):
    out = ""

    for approach in APPROACHES:
        out += " & " + approach

    out += " \\\\\n"

    for benchmark in BENCHMARKS:
        out += benchmark + " "
        for approach in APPROACHES:
            r = d[benchmark, approach]
            out += f"& {r[f'{l_or_r}_mean']} \\pm {r[f'{l_or_r}_stdev']} "
        out += "\\\\\n"

    return out

print(make_plot("latency"))
print(make_plot("running"))