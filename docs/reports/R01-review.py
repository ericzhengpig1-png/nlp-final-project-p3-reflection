"""Offline reviewer. Pass all complete batch directories and --candidate as recorded."""
import argparse
import hashlib
import json
import re
import csv
from collections import Counter
from datetime import datetime
from pathlib import Path


REPORTS = Path(__file__).resolve().parent
ROOT = REPORTS.parents[1]
ELIGIBILITY = REPORTS / "R01-eligibility.json"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def trace(path):
    return [(i, json.loads(line)) for i, line in enumerate(path.open(encoding="utf-8"), 1)]


def digest(rows, condition, first=False):
    h = hashlib.sha256()
    for _, x in rows:
        if x.get("condition") != condition or x["event"] in ("unit_start", "first_attempt_audit"):
            continue
        if first and (x["attempt"] != 1 or x.get("kind") == "reflection" or x["event"] == "reflection"):
            continue
        fields = {k: v for k, v in x.items() if k not in (
            "condition", "request_seconds", "inference_seconds")}
        h.update(json.dumps(fields, sort_keys=True).encode() + b"\n")
    return h.hexdigest()


def audit_unit(rows, cond, label, instruction):
    unit = [(i, x) for i, x in rows if x.get("condition") == cond]
    event = lambda name: [(i, x) for i, x in unit if x["event"] == name]
    resets = event("reset")
    ends = event("attempt_end")
    assert [x["attempt"] for _, x in ends] == list(range(1, len(ends)+1)) and len(ends) <= 3
    assert len(ends) == len(resets) and len({x["initial_state_sha256"] for _, x in resets}) == 1
    wins = [x["success"] for _, x in ends]
    assert not any(wins[:-1]) and (wins[-1] or len(ends) == 3)
    for (_, end), (_, reset) in zip(ends, resets):
        steps = [s for _, s in event("environment_step") if s["attempt"] == end["attempt"]]
        assert len(steps) == end["env_actions"] <= 30 and end["policy_turns"] <= 49
        assert end["success"] == any(s["won"] for s in steps)
        assert reset["initial_state_sha256"] == reset["expected_state_sha256"]
    req, rsp = event("model_request"), event("model_response")
    assert len(req) == len(rsp)
    cost = Counter()
    for (a, q), (b, r) in zip(req, rsp):
        assert a < b and (q["seed"], q["kind"], q["attempt"]) == (r["seed"], r["kind"], r["attempt"])
        if q["kind"] == "reflection":
            assert instruction and q["prompt"].startswith(instruction + " Here are two examples:")
        if q["kind"] == "action" and q["policy_turn"] == 1:
            assert all(m.strip() in q["prompt"] for m in resets[q["attempt"]-1][1]["memory"])
        cost["calls"] += 1
        for k in ("input_tokens", "output_tokens", "inference_seconds"):
            cost[k] += r[k]
        assert not r["truncated"]
    reflections = event("reflection")
    assert len(reflections) == (len(ends)-1 if instruction else 0)
    take = None
    for i, x in event("environment_step"):
        if x["attempt"] != 2 or not re.match(r"take\s+" + label["target"] + r"(?:\s|$)", x["action"]):
            continue
        m = re.fullmatch(r"You pick up the (.+?) from the (.+?)\.", x["observation"])
        take = dict(line=i, action=x["action"], feedback=x["observation"],
                    verified=bool(m and label["pre_move_sources"].get(m[1], {}).get("location") == m[2]))
        break
    return dict(wins=wins, end_lines=[i for i, _ in ends], cost=dict(cost), first_take=take,
                reflections=[dict(line=i, text=x["text"]) for i, x in reflections],
                first_hash=digest(rows, cond, True), all_hash=digest(rows, cond))


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("batches", type=Path, nargs="+")
    cli.add_argument("--candidate", required=True)
    cli.add_argument("--output", type=Path, required=True)
    cli.add_argument("--historical", action="store_true")
    cli.add_argument("--scheduler", type=Path, help="Final download of the scheduler control directory")
    args = cli.parse_args()
    # Git may check out CRLF on Windows. Verify the originally frozen content with LF.
    frozen_lf = ELIGIBILITY.read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(frozen_lf).hexdigest() == "31ed524fdd7cea0c419c5d91bc4a4037fb54fc22529fcc65bcd6bf643296d3b0"
    labels = {(x["seed"], x["index"]): x for x in read(ELIGIBILITY)["pairs"]}
    assert len(set(args.batches)) == len(args.batches)
    results = {}
    for batch in args.batches:
        man = read(batch / "manifest.json")
        seed = man["schedule"][0]["seed"]
        pair = (seed, man["task_index"])
        label = labels[pair]
        historical = ROOT / label["history_path"]
        past = read(historical.parent / "manifest.json")
        current_trace = trace(batch / "trace.jsonl")
        old_trace = trace(historical)
        conditions = ["A", "B", args.candidate]
        if not args.historical:
            assert sorted(man["conditions"]) == sorted(conditions)
            assert man["instructions"][args.candidate] == (ROOT / "prompts/reflection_candidates/s1_observation_v2.txt").read_text().strip()
        for field in ("config", "game_sha256", "runtime_sha256", "gpu_type_driver", "alfworld", "textworld"):
            assert man[field] == past[field], (batch, field)
        assert man["instructions"]["A"] is None and man["instructions"]["B"] == past["instructions"]["B"]
        assert all(x["seed"] == seed and x["task_id"] == label["task_id"] for x in man["schedule"])
        assert [x["condition"] for _, x in current_trace if x["event"] == "unit_start"] == [x["condition"] for x in man["schedule"]]
        units = {c: audit_unit(current_trace, c, label, man["instructions"][c]) for c in conditions}
        assert len({v["first_hash"] for v in units.values()}) == 1
        assert units["A"]["first_hash"] == digest(old_trace, "A", True)
        controls = {c: units[c]["all_hash"] == digest(old_trace, c) for c in ("A", "B")}
        rid = f"{seed}/{pair[1]}"
        assert rid not in results
        results[rid] = dict(units=units, eligible=label["eligible"], path=str(batch), controls_identical=controls,
                            trace_sha256=hashlib.sha256((batch / "trace.jsonl").read_bytes()).hexdigest())
        job_file = batch.with_name(batch.name+"-job") / "job.json"
        if job_file.exists():
            job = read(job_file)
            assert job["exit_code"] == 0 and str(job["unischeduler_job_id"]) == str(man["unischeduler_job_id"])
            assert job["ended_epoch"] - job["started_epoch"] == job["wrapper_seconds"]
            results[rid]["job"] = job
    if args.scheduler:
        with (args.scheduler / "jobs.tsv").open() as ledger:
            jobs = list(csv.DictReader(ledger, delimiter="\t"))
        assert len(jobs) == len(results) == len(labels)
        assert len({j["job_id"] for j in jobs}) == len(jobs)
        for line in jobs:
            r = results[f"{line['seed']}/{line['task_index']}"]
            jid = line["job_id"]
            assert str(r["job"]["unischeduler_job_id"]) == jid
            assert Path(r["path"]).name == line["run_id"]
            raw = (args.scheduler / f"job-{jid}.txt").read_text()
            joined = re.sub(r"\n\s+", " ", raw)
            assert f"Job <{jid}>" in raw and "Status <DONE>" in joined
            assert "Queue <ai>" in joined and "GPUs <mig=2>" in joined
            times = []
            for name in ("Started", "Done successfully"):
                stamp = re.search(r"^(\w+ \w+\s+\d+ \d+:\d+:\d+): " + name, raw, re.M)
                assert stamp, (jid, name)
                times.append(datetime.strptime("2026 " + stamp[1], "%Y %a %b %d %H:%M:%S"))
            r["scheduler_seconds"] = (times[1]-times[0]).total_seconds()
            assert 0 <= r["job"]["wrapper_seconds"] <= r["scheduler_seconds"]
    args.output.write_text(json.dumps(results, indent=2)+"\n", encoding="utf-8")


if __name__ == "__main__":
    main()
