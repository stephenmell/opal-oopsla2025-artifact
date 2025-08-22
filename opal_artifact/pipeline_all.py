from pipeline_common import *
import subprocess
import argparse

parser = argparse.ArgumentParser()

parser.add_argument(
    "--overwrite",
    action="store_true",
    help="Overwrite existing result",
)

args = parser.parse_args()

for trial in TRIALS:
    for benchmark in BENCHMARKS:
        for approach in APPROACHES:
            subprocess.run([
                "python",
                os.path.join(BASE_PATH, "opal_artifact/pipeline_run.py"),
                "--benchmark", benchmark,
                "--approach", approach,
                "--trial", str(trial)
            ] + (["--overwrite"] if args.overwrite else []))