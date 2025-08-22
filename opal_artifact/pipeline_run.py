import argparse
import os
import recordreplay
import cd_model_server_wrapper
import time
import seq_me
import seq_scd
import seq_speak
import seq_tot
import seq_tu
import exp_me
import exp_speak
import exp_tu
import exp_stot
import exp_scd
import sys
import json
import semantics
import exp_common
from pipeline_common import *


def main(benchmark, approach, trial, overwrite):
    output_path = OUTPUT_PATH_TEMPLATE(benchmark, approach, trial)
    if os.path.exists(output_path) and not overwrite:
        print(f'Output path "{output_path}" exists! Aborting.')
        sys.exit(0)

    match args.benchmark:
        case "cityexcursions":
            recording_bname = "me"
            need_model_server = False
        case "texttospeech":
            recording_bname = "shell"
            need_model_server = False
        case "factcheck":
            recording_bname = "tu"
            need_model_server = False
        case "treeofthoughts":
            recording_bname = "stot"
            need_model_server = False
        case "jsondec":
            recording_bname = None
            need_model_server = True
        case x:
            assert False, x

    if recording_bname is not None:
        recording_path = os.path.join(
            BASE_PATH, f"openai_determinizer/recordings/{recording_bname}-{trial}.json"
        )
        rrserver = recordreplay.RecordReplayServer()
        rrserver.start_replay(recording_path)
    else:
        rrserver = None

    if need_model_server:
        mserver = cd_model_server_wrapper.CDModelServer()
        mserver.start()
    else:
        mserver = None

    def run_python():
        match benchmark:
            case "cityexcursions":
                assert rrserver is not None
                res = seq_me.main(rrserver.get_openai_sync())
            case "texttospeech":
                assert rrserver is not None
                res = seq_speak.main(rrserver.get_openai_sync())
            case "factcheck":
                assert rrserver is not None
                res = seq_tu.main(
                    rrserver.get_openai_sync(), rrserver.get_wikipedia_base()
                )
            case "treeofthoughts":
                assert rrserver is not None
                res = seq_tot.main(rrserver.get_openai_async())
            case "jsondec":
                assert mserver is not None
                res = seq_scd.main(mserver.get_endpoint())
            case x:
                assert False, x
        return res

    def run_opal(semant):
        openai_async = rrserver.get_openai_async() if rrserver is not None else None
        exp_common_inst = exp_common.exp_common_init(openai_async)
        match benchmark:
            case "cityexcursions":
                expr = exp_me.construct(exp_common_inst)
            case "texttospeech":
                expr = exp_speak.construct(exp_common_inst)
            case "factcheck":
                assert rrserver is not None
                expr = exp_tu.construct(exp_common_inst, rrserver.get_wikipedia_base())
            case "treeofthoughts":
                expr = exp_stot.construct(exp_common_inst)
            case "jsondec":
                assert mserver is not None
                expr = exp_scd.construct(exp_common_inst, mserver.get_endpoint())
            case x:
                assert False, x

        t_start = time.perf_counter()
        _trace = tuple(semant(expr))
        _t_end = time.perf_counter()
        timings = exp_common_inst.get_timings(t_start)
        res = min(timings), max(timings)
        return res

    def run_bash(use_pash: bool):
        openai_async = rrserver.get_openai_async() if rrserver is not None else None
        exp_common_inst = exp_common.exp_common_init(openai_async)

        match benchmark:
            case "cityexcursions":
                bench_name = "nested"
            case "texttospeech":
                bench_name = "simple-shell"
            case "factcheck":
                bench_name = "tu-streaming"
            case "treeofthoughts":
                bench_name = "tot"
            case "jsondec":
                assert False, "not supported"
                assert mserver is not None
                expr = exp_scd.construct(exp_common_inst, mserver.get_endpoint())
            case x:
                assert False, x
        cwd = os.path.join(BASE_PATH, f"shell")
        path = os.path.join(cwd, f"{bench_name}.sh")

        env = {}
        env["GPT_KEY"] = "dummy"
        if rrserver is not None:
            env["GPT_ENDPOINT"] = rrserver.get_openai_base()
        if rrserver is not None:
            env["WIKI_ENDPOINT"] = rrserver.get_wikipedia_base()
        if mserver is not None:
            env["CDM_ENDPOINT"] = mserver.get_endpoint()

        if use_pash:
            # cmd = [os.path.join("/opt/pash", "pa.sh"), "--r_split", "--dgsh_tee", "-w", "8", "-d", "1", path]
            cmd = [
                os.path.join("/opt/pash", "pa.sh"),
                "--r_split",
                "--dgsh_tee",
                "-w",
                "8",
                path,
            ]
        else:
            cmd = ["bash", path]
        return run_shell_program_with_external_timing(cwd, env, cmd)

    def run_sglang(is_verbatim: bool):
        cwd = os.path.join(BASE_PATH, f"sglang")
        assert benchmark in {
            "cityexcursions",
            "texttospeech",
            "treeofthoughts",
        }, f"{benchmark} not supported by SGLang"
        gpt_endpoint = rrserver.get_openai_base() if rrserver is not None else "none"
        # wiki_endpoint = (
        #     rrserver.get_wikipedia_base() if rrserver is not None else "none"
        # )
        # cdm_endpoint = mserver.get_endpoint() if mserver is not None else "none"
        cmd = [
            "python",
            "main.py",
            benchmark,
            "verbatim" if is_verbatim else "futures",
            gpt_endpoint,
            # wiki_endpoint,
            # cdm_endpoint,
        ]
        env = {}
        return run_shell_program_with_internal_timing(cwd, env, cmd)

    def run_manual():
        cwd = os.path.join(BASE_PATH, f"rust_manual_baseline")
        gpt_endpoint = rrserver.get_openai_base() if rrserver is not None else "none"
        wiki_endpoint = (
            rrserver.get_wikipedia_base() if rrserver is not None else "none"
        )
        cdm_endpoint = mserver.get_endpoint() if mserver is not None else "none"
        cmd = [
            "cargo",
            "run",
            "--",
            benchmark,
            gpt_endpoint,
            wiki_endpoint,
            cdm_endpoint,
        ]
        env = {}
        return run_shell_program_with_internal_timing(cwd, env, cmd)

    match approach:
        case "python":
            res = run_python()
        case "opal":
            res = run_opal(semantics.reduce_graph_opportunistic)
        case "opal_cbv":
            res = run_opal(semantics.reduce_graph_sequential)
        case "bash":
            res = run_bash(False)
        case "pash":
            res = run_bash(True)
        case "sglang_verbatim":
            res = run_sglang(True)
        case "sglang_futures":
            res = run_sglang(False)
        case "manual":
            res = run_manual()
        case x:
            assert False, x

    if rrserver is not None:
        rrserver.stop()

    if mserver is not None:
        mserver.stop()

    with open(output_path, "w") as f:
        json.dump(res, f)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--benchmark",
        type=str,
        choices=BENCHMARKS,
        required=True,
        help="The benchmark to run.",
    )

    parser.add_argument(
        "--approach",
        type=str,
        choices=APPROACHES,
        required=True,
        help="The approach to use.",
    )

    parser.add_argument(
        "--trial", type=int, required=True, help="Trial number (integer)."
    )

    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing result",
    )

    args = parser.parse_args()

    main(args.benchmark, args.approach, args.trial, args.overwrite)
