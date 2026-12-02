"""Paired development screening; --check-only never contacts a model server."""
import argparse
import json
import os
import platform
import re
import signal
import sys
import time
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.run_baseline import PREFIXES, git, reflexion_assets, run_task, sha256
from src.agent.llama_server import LlamaServer
from src.reflection.instructions import reflection_prompt


R01 = os.getenv("P3_EXPERIMENT") == "r01"
R02 = os.getenv("P3_EXPERIMENT") == "r02"
LOCAL_ITER = os.getenv("P3_EXPERIMENT") == "local-iter"
CONDITIONS = ("A", "B", "S1v2") if R01 else ("A", "B", "S1", "S2", "S3", "S4", "S5")
SUPPLEMENTARY = os.getenv("P3_EXPERIMENT") == "supplementary-4053"
SEEDS = (4053,) if SUPPLEMENTARY else (4051, 4052)
TASK_COUNT = 20 if SUPPLEMENTARY else 10
PROTOCOL_PATH = ROOT / ("experiments/supplementary_4053/protocol.json" if SUPPLEMENTARY else "configs/seven_arm.json")
if R01:
    PROTOCOL_PATH = ROOT / "configs/r01.json"
elif R02:
    CONDITIONS = ("A", "B", "S1v3")
    PROTOCOL_PATH = ROOT / "configs/r02.json"
elif LOCAL_ITER:
    CONDITIONS = ("A", "B", "SLocal")
    PROTOCOL_PATH = ROOT / "configs/local-iter.json"
REGISTRY_PATH = ROOT / ("experiments/supplementary_4053/registry.json" if SUPPLEMENTARY else "configs/task_registry.json")
EXPERIMENT_LABEL = ("original-development-r02-s1v3" if R02 else
                    ("supplementary-development" if SUPPLEMENTARY else "original-development"))
COST_KEYS = ("model_calls", "input_tokens", "output_tokens", "inference_seconds", "env_actions")
AUDIT_FIELDS = {
    "reset": ("initial_state_sha256", "memory"),
    "model_request": ("kind", "seed", "prompt_sha256"),
    "model_response": ("kind", "seed", "output"),
    "environment_step": ("command", "state_sha256", "won", "done"),
    "thought": ("text",),
    "attempt_end": ("success", "reason", "env_actions", "policy_turns"),
}


def read_frozen(path, expected):
    text = path.read_text(encoding="utf-8")
    if sha256(text.encode()) != expected:
        raise ValueError(f"Frozen file hash mismatch: {path}")
    return text


def instruction_position(protocol, condition):
    if LOCAL_ITER and condition == "SLocal":
        return protocol["conditions"][condition].get("position", "prefix")
    return "prefix"


def load_inputs():
    protocol = json.loads(PROTOCOL_PATH.read_bytes())
    if tuple(protocol["conditions"]) != CONDITIONS or tuple(protocol["seeds"]) != SEEDS:
        raise ValueError(f"Expected the frozen conditions and frozen seeds {SEEDS}")
    if (R02 or LOCAL_ITER) and (protocol["conditions"]["A"] is not None or not all(protocol["conditions"][c] for c in CONDITIONS[1:])):
        raise ValueError("The three-arm run requires B and a candidate instruction, with no instruction for A")
    if LOCAL_ITER:
        candidate = protocol["conditions"]["SLocal"]
        if (not re.fullmatch(r"r0[345]-[a-z0-9][a-z0-9-]{0,71}", protocol["protocol"])
                or protocol["hash_encoding"] != "UTF-8 text with LF newlines"
                or protocol["baseline_sha256"] != "5edb6c26f616cec8a76586ced9a9b0681375101f86582de9bac619f1c251ef44"
                or protocol["registry_sha256"] != "badfd3eaccf12cffaeb1d11769bd0f10e60b6c41789d24dd968c07f2d3667da2"
                or protocol["conditions"]["B"] != {
                    "file": "prompts/reflection_candidates/b_original_instruction.txt",
                    "sha256": "056f6193227416b9ac188daf677b559e17dff5757af57236c968f4608f468723",
                }
                or not re.fullmatch(r"prompts/reflection_candidates/[a-z0-9_-]+\.txt", candidate["file"])
                or not re.fullmatch(r"[0-9a-f]{64}", candidate["sha256"])
                or instruction_position(protocol, "SLocal") not in ("prefix", "before-plan")
                or candidate["sha256"] == protocol["conditions"]["B"]["sha256"]):
            raise ValueError("Local iteration protocol changed a frozen control or has an invalid candidate")
    config = json.loads(read_frozen(ROOT / "configs/baseline.json", protocol["baseline_sha256"]))
    registry = json.loads(read_frozen(REGISTRY_PATH, protocol["registry_sha256"]))
    if (version("alfworld"), version("textworld")) != (config["alfworld"]["version"], config["alfworld"]["textworld"]):
        raise ValueError("Install the pinned ALFWorld/TextWorld versions")
    tasks = registry["development"]
    if len(tasks) != TASK_COUNT or len(set(tasks)) != TASK_COUNT or set(tasks) & set(registry["held_out"]):
        raise ValueError(f"Expected {TASK_COUNT} unique development tasks, disjoint from held_out")
    if (R02 or LOCAL_ITER) and any(Path(task).parts[1:2] != ("valid_seen",) for task in tasks):
        raise ValueError("R02 development tasks must use valid_seen")
    if SUPPLEMENTARY:
        selection = json.loads(read_frozen(ROOT / "experiments/supplementary_4053/selection.json", protocol["selection_sha256"]))
        original = json.loads((ROOT / "configs/task_registry.json").read_bytes())
        if (tasks != selection['tasks'] or registry['held_out'] != original['held_out'] or
                set(tasks) & set(original['development']) or
                any(t.split('/')[-1] in registry['excluded_trial_ids'] or '/valid_seen/' not in t for t in tasks)):
            raise ValueError("Supplementary task overlap or selection drift")
    instructions = {condition: read_frozen(ROOT / item["file"], item["sha256"]).strip() if item else None
                    for condition, item in protocol["conditions"].items()}
    assets = reflexion_assets(config)
    original = assets[1]("prefix check", [])
    if not original.startswith(instructions["B"] + " Here are two examples:"):
        raise ValueError("B instruction differs from the upstream prefix")
    for condition in CONDITIONS[2:]:
        reflection_prompt(assets[1], "prefix check", [], instructions[condition],
                          position=instruction_position(protocol, condition))
    games = {}
    for task_id in tasks:
        game = (ROOT / "data/alfworld" / task_id / "game.tw-pddl").resolve()
        if not json.loads(game.read_bytes())["solvable"]:
            raise ValueError(f"Unsolvable task: {task_id}")
        games[task_id] = game
        if SUPPLEMENTARY and sha256(game.read_bytes()) != selection['game_sha256'][task_id]:
            raise ValueError(f"Supplementary task hash mismatch: {task_id}")
    if {game.parts[-3].split("-")[0] for game in games.values()} != set(PREFIXES):
        raise ValueError("Development tasks must cover all six task types")
    return protocol, config, tasks, instructions, games, assets


def make_schedule(tasks, seeds, conditions=CONDITIONS, task_offset=0):
    if not seeds or list(seeds) != [seed for seed in SEEDS if seed in seeds]:
        raise ValueError(f"Seeds must be a nonempty ordered subset of {SEEDS}")
    if (R01 or R02 or SUPPLEMENTARY or LOCAL_ITER) and tuple(conditions) != CONDITIONS:
        raise ValueError("This campaign requires all frozen conditions")
    if tuple(conditions) != tuple(c for c in CONDITIONS if c in conditions) or not {'A', 'B'} <= set(conditions):
        raise ValueError("Conditions must be an ordered unique subset including A and B")
    schedule = []
    for seed in seeds:
        for index, task_id in enumerate(tasks):
            offset = (task_offset + index + SEEDS.index(seed)) % len(CONDITIONS)
            for condition in CONDITIONS[offset:] + CONDITIONS[:offset]:
                if condition in conditions:
                    schedule.append(dict(seed=seed, task_id=task_id, condition=condition))
    return schedule


def select_inputs(inputs, smoke=False, task_index=None):
    if not smoke and task_index is None:
        return inputs
    protocol, config, tasks, instructions, games, assets = inputs
    index = 0 if smoke else task_index
    tasks = tasks[index:index + 1]
    return protocol, config, tasks, instructions, {t: games[t] for t in tasks}, assets


def summarize(results, seeds, task_count, conditions=CONDITIONS):
    per_seed, paired = {}, {}
    for seed in seeds:
        by_condition = {c: {r["task_id"]: r for r in results if r["seed"] == seed and r["condition"] == c}
                        for c in conditions}
        per_seed[str(seed)], paired[str(seed)] = {}, {}
        for condition, rows in by_condition.items():
            attempts = {task: row["attempts"] for task, row in rows.items()}
            first = sum(a[0] for a in attempts.values())
            total = sum(any(a) for a in attempts.values())
            failures = len(rows) - first
            recovered = sum(not a[0] and any(a[1:]) for a in attempts.values())
            per_seed[str(seed)][condition] = {
                "completed_tasks": len(rows), "expected_tasks": task_count,
                "first_successes": first, "first_success_rate": first / len(rows) if rows else None,
                "total_successes": total, "cumulative_success_rate": total / len(rows) if rows else None,
                "initial_failures": failures, "recovered": recovered,
                "recovery_rate": recovered / failures if failures else None,
                "attempts": attempts,
                **{key: sum(r.get("cost", {}).get(key, 0) for r in rows.values()) for key in COST_KEYS},
            }
            paired[str(seed)][condition] = {}
            for reference in ("A", "B"):
                common = rows.keys() & by_condition[reference].keys()
                wins = sum(any(rows[t]["attempts"]) and not any(by_condition[reference][t]["attempts"]) for t in common)
                losses = sum(not any(rows[t]["attempts"]) and any(by_condition[reference][t]["attempts"]) for t in common)
                paired[str(seed)][condition][reference] = {
                    "paired_tasks": len(common), "wins": wins, "losses": losses,
                    "ties": len(common) - wins - losses, "net_successes": wins - losses,
                }
    complete = len(results) == len(seeds) * task_count * len(conditions)
    mean = None
    if complete:
        mean = {c: {"cumulative_success_rate": sum(per_seed[str(s)][c]["cumulative_success_rate"] for s in seeds) / len(seeds),
                    "net_successes_vs_A": sum(paired[str(s)][c]["A"]["net_successes"] for s in seeds) / len(seeds),
                    "net_successes_vs_B": sum(paired[str(s)][c]["B"]["net_successes"] for s in seeds) / len(seeds)}
                for c in conditions}
    return {"per_seed": per_seed, "paired": paired, "mean_over_requested_seeds": mean,
            "unique_tasks": task_count, "note": "Repeated seeds are not independent tasks; partial rates use completed tasks only."}


def write_json(path, data):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def execute(run, server, seeds, inputs, smoke=False, task_index=None, conditions=CONDITIONS):
    protocol, config, tasks, instructions, games, assets = inputs
    schedule = make_schedule(tasks, seeds, conditions, task_offset=task_index or 0)
    run.mkdir(parents=True, exist_ok=False)
    start = time.perf_counter()
    metadata = {
        "mode": "smoke" if smoke else ("shard" if task_index is not None else "screening"),
        "task_index": task_index, "conditions": list(conditions),
        "runtime_sha256": os.getenv("P3_RUNTIME_SHA256"), "gpu_type_driver": os.getenv("P3_GPU_TYPE_DRIVER"),
        "run_id": run.name, "git_commit": git("rev-parse", "HEAD"),
        "git_dirty": bool(git("status", "--porcelain")), "protocol": protocol, "config": config,
        "protocol_sha256": sha256(PROTOCOL_PATH.read_text(encoding="utf-8").encode()),
        "experiment_label": EXPERIMENT_LABEL,
        "instructions": instructions, "schedule": schedule,
        "game_sha256": {t: sha256(g.read_bytes()) for t, g in games.items()},
        "python": sys.version, "platform": platform.platform(), "hostname": platform.node(),
        "alfworld": version("alfworld"), "textworld": version("textworld"),
        "started_utc": datetime.now(timezone.utc).isoformat(), "command": sys.argv, "server": server,
        "slurm_job_id": os.environ.get("SLURM_JOB_ID"), "unischeduler_job_id": os.environ.get("JH_JOBID"),
        "unischeduler_gpu_allocation": os.environ.get("JH_GPU_RANK"),
        "cuda_visible_devices": os.environ.get("CUDA_VISIBLE_DEVICES"),
        "job_log_dir": os.environ.get("P3_JOB_LOG_DIR"),
        "source_sha256": {str(p.relative_to(ROOT)): sha256(p.read_bytes())
                          for folder in ("scripts", "src") for p in sorted((ROOT / folder).rglob("*.py"))},
    }
    write_json(run / "manifest.json", metadata)
    results, reset_hashes, first_attempts = [], {}, {}
    current, audit = {}, []
    cost = dict.fromkeys(COST_KEYS, 0)
    all_cost = dict.fromkeys(COST_KEYS, 0)
    status, error_text = "running", None
    with (run / "trace.jsonl").open("x", encoding="utf-8", buffering=1) as trace, \
            (run / "task_results.jsonl").open("x", encoding="utf-8", buffering=1) as completed:
        def record(event, **fields):
            trace.write(json.dumps({"event": event, **current, **fields}, ensure_ascii=False) + "\n")
            if event == "model_request":
                for target in (cost, all_cost):
                    target["model_calls"] += 1
            if event == "model_response":
                for target in (cost, all_cost):
                    for key in ("input_tokens", "output_tokens", "inference_seconds"):
                        target[key] += fields[key]
            if event == "environment_step":
                cost["env_actions"] += 1
                all_cost["env_actions"] += 1
            # Reflection is generated after failure, while its context still says attempt=1.
            if fields.get("attempt") == 1 and event in AUDIT_FIELDS and fields.get("kind") != "reflection":
                audit.append([event, {k: fields[k] for k in AUDIT_FIELDS[event]}])

        def save_summary():
            summary = summarize(results, seeds, len(tasks), conditions)
            if status != "complete":
                summary["mean_over_requested_seeds"] = None
            summary.update(status=status, error=error_text, completed_units=len(results), expected_units=len(schedule),
                           mode=metadata["mode"], conditions=list(conditions),
                           wall_seconds=time.perf_counter() - start, all_cost_including_incomplete=all_cost,
                           active_unit=current if status != "complete" else None,
                           full_two_seed_screening=not smoke and status == "complete" and len(tasks) == 10
                           and tuple(seeds) == SEEDS and tuple(conditions) == CONDITIONS)
            write_json(run / "summary.json", summary)

        try:
            save_summary()
            model = LlamaServer(server, config["model"], record)
            for current in schedule:
                audit = []
                cost = dict.fromkeys(COST_KEYS, 0)
                condition = current["condition"]
                record("unit_start")
                position = instruction_position(protocol, condition)
                placement = {"reflection_position": position} if position != "prefix" else {}
                outcomes = run_task(games[current["task_id"]], condition, {**config, "seed": current["seed"]},
                                    assets, model, record, reset_hashes,
                                    reflection_instruction=instructions[condition] if condition.startswith("S") else None,
                                    **placement)
                fingerprint = sha256(json.dumps(audit, sort_keys=True).encode())
                key = (current["seed"], current["task_id"])
                reference = first_attempts.setdefault(key, {"condition": condition, "sha256": fingerprint})
                matched = reference["sha256"] == fingerprint
                record("first_attempt_audit", sha256=fingerprint, reference=reference, matched=matched)
                row = {**current, "attempts": outcomes, "cost": dict(cost), "first_attempt_sha256": fingerprint,
                       "first_attempt_matches": matched}
                results.append(row)
                completed.write(json.dumps(row, ensure_ascii=False) + "\n")
                if not matched:
                    raise RuntimeError("First-attempt mismatch: inspect input/seed/backend determinism before interpreting reflection effects")
                save_summary()
                print(f'{len(results)}/{len(schedule)} seed={current["seed"]} {condition} {current["task_id"]}: {outcomes}', flush=True)
            status = "complete"
        except (Exception, KeyboardInterrupt) as error:
            status = "interrupted" if isinstance(error, KeyboardInterrupt) else "failed"
            error_text = f"{type(error).__name__}: {error}"
            record("run_error", error=error_text)
            raise
        finally:
            save_summary()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-only", action="store_true", help="Check frozen inputs without any model requests")
    parser.add_argument("--smoke", action="store_true", help="Separate smoke run: first development task, all groups, seed 4051")
    parser.add_argument("--task-index", type=int, choices=range(TASK_COUNT), help="One development task per short job; requires one seed")
    parser.add_argument("--conditions", nargs="+", choices=CONDITIONS, default=list(CONDITIONS))
    parser.add_argument("--run-id", help="New directory under logs/; never overwritten")
    parser.add_argument("--seeds", type=int, nargs="+", choices=SEEDS)
    parser.add_argument("--server", default="http://127.0.0.1:8080")
    args = parser.parse_args()
    if LOCAL_ITER:
        parser.error("Local iteration requires the Windows launcher and WSL preflight")
    if (R01 or R02) and (args.smoke or (not args.check_only and (args.task_index is None or not os.getenv("JH_JOBID")))):
        parser.error(f"R{'02' if R02 else '01'} requires a scheduled school GPU shard")
    if SUPPLEMENTARY and args.smoke:
        parser.error("Supplementary first shard is the running check; no separate smoke")
    args.seeds = args.seeds or ([4051] if args.smoke else list(SEEDS))
    if args.smoke and args.seeds != [4051]:
        parser.error("--smoke uses only seed 4051")
    if args.task_index is not None and (args.smoke or len(args.seeds) != 1):
        parser.error("--task-index requires one seed and cannot be combined with --smoke")
    if not args.check_only and (not args.run_id or not args.run_id.isascii() or
                               not args.run_id.replace("-", "").replace("_", "").isalnum()):
        parser.error("--run-id must contain ASCII letters, digits, hyphens or underscores")
    inputs = select_inputs(load_inputs(), args.smoke, args.task_index)
    schedule = make_schedule(inputs[2], args.seeds, args.conditions, task_offset=args.task_index or 0)
    if args.check_only:
        print(json.dumps({"check": "passed", "mode": "smoke" if args.smoke else ("shard" if args.task_index is not None else "screening"),
                          "conditions": args.conditions, "seeds": args.seeds, "task_index": args.task_index,
                          "tasks": len(inputs[2]), "units": len(schedule), "model_requests": 0}, indent=2))
        return
    if git("status", "--porcelain"):
        raise RuntimeError("Commit all changes before collecting experiment results")

    def terminate(signum, frame):
        raise KeyboardInterrupt(f"signal {signum}")

    signal.signal(signal.SIGTERM, terminate)
    execute(ROOT / "logs" / args.run_id, args.server, args.seeds, inputs, smoke=args.smoke,
            task_index=args.task_index, conditions=args.conditions)


if __name__ == "__main__":
    main()
