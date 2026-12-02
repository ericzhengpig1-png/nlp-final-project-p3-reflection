"""WSL child for a frozen full local RTX 5060 prompt iteration."""
import argparse
import json
import os
import re
import signal
import subprocess
import sys
from pathlib import Path

CONDITIONS = ("A", "B", "SLocal")
SEEDS = (4051, 4052)


def prepare(args):
    repo, output = args.repo.resolve(strict=True), args.output.resolve()
    if Path("/mnt/d") not in output.parents or not output.parent.is_dir() or output.exists() or args.output.is_symlink():
        raise ValueError("--output must be a new directory under /mnt/d with an existing parent")
    endpoint = re.fullmatch(r"http://127\.0\.0\.1:([0-9]+)", args.server)
    if endpoint is None or not 1024 <= int(endpoint[1]) <= 65535:
        raise ValueError("Use the owned Windows Vulkan server on an explicit high port at 127.0.0.1")
    if not re.fullmatch(r"[0-9a-f]{64}", args.runtime_sha256):
        raise ValueError("--runtime-sha256 must be a lowercase SHA-256 digest")
    if any(os.getenv(k) for k in ("JH_JOBID", "JH_GPU_RANK", "SLURM_JOB_ID", "P3_CONTAINER")):
        raise ValueError("The local diagnostic must not inherit scheduler allocation variables")

    def git(*command):
        return subprocess.check_output(["git", "--no-optional-locks", *command], cwd=repo, text=True).strip()

    if (not re.fullmatch(r"[0-9a-f]{40}", args.expected_commit)
            or not re.fullmatch(r"[0-9a-f]{64}", args.protocol_sha256)
            or git("rev-parse", "HEAD") != args.expected_commit
            or Path(git("rev-parse", "--show-toplevel")).resolve() != repo):
        raise ValueError("Use the expected standalone frozen WSL checkout and protocol hashes")
    if git("status", "--porcelain"):
        raise ValueError("The frozen WSL checkout is dirty")
    os.environ["P3_EXPERIMENT"] = "local-iter"
    os.environ["P3_RUNTIME_SHA256"] = args.runtime_sha256
    os.environ["P3_GPU_TYPE_DRIVER"] = json.dumps([["NVIDIA GeForce RTX 5060 Laptop GPU (Vulkan0)", "573.24"]])
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(repo))
    from scripts import run_experiment as experiment

    if (experiment.ROOT != repo or not experiment.LOCAL_ITER or experiment.CONDITIONS != CONDITIONS or
            experiment.SEEDS != SEEDS or
            experiment.sha256(experiment.PROTOCOL_PATH.read_text(encoding="utf-8").encode()) != args.protocol_sha256):
        raise ValueError("Wrong frozen local iteration runner or protocol")
    inputs = experiment.load_inputs()
    schedule = experiment.make_schedule(inputs[2], SEEDS, CONDITIONS)
    keys = {(row["seed"], row["task_id"], row["condition"]) for row in schedule}
    expected_keys = {(seed, task, condition)
                     for seed in SEEDS for task in inputs[2] for condition in CONDITIONS}
    if len(inputs[2]) != 10 or keys != expected_keys or len(keys) != len(schedule) or len(schedule) != 60:
        raise ValueError("Expected the complete 60-cell local schedule")
    label = f"original-development-{inputs[0]['protocol']}-local-rtx5060-vulkan-full"
    return experiment, output, inputs, schedule, label


def terminate(signum, frame):
    raise KeyboardInterrupt(f"signal {signum}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--server", required=True)
    parser.add_argument("--runtime-sha256", required=True)
    parser.add_argument("--expected-commit", required=True)
    parser.add_argument("--protocol-sha256", required=True)
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    try:
        experiment, output, inputs, schedule, label = prepare(args)
    except (OSError, RuntimeError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Local iteration preflight failed: {error}\n")
    print(json.dumps({"check": "passed", "experiment_label": label,
                      "commit": args.expected_commit, "protocol_sha256": args.protocol_sha256,
                      "seeds": SEEDS, "tasks": len(inputs[2]), "conditions": CONDITIONS,
                      "units": len(schedule), "model_requests": 0}), flush=True)
    if args.check_only:
        return
    signal.signal(signal.SIGTERM, terminate)
    experiment.EXPERIMENT_LABEL = label
    experiment.execute(output, args.server, SEEDS, inputs, conditions=CONDITIONS)


if __name__ == "__main__":
    main()
