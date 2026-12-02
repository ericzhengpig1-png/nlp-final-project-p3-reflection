"""Launch one frozen full A/B/SLocal development iteration on Windows Vulkan."""
import argparse
import hashlib
import json
import re
import socket
import subprocess
import time
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT.parent / "p3-assets"
PIN = {
    "llama-server.exe": "dfd23267c514f055ec7a0357175d47d79af79bfced21be0e969e08e8de24d1f6",
    "ggml-vulkan.dll": "7fa3c014b59a68c68292b5e2b980838466be39a6064e23bfc9165e5587c361f0",
    "weights": "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e",
}
DISTRO = "Ubuntu-22.04"
FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def require(yes, message):
    if not yes:
        raise ValueError(message)


def digest(path):
    hashed = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            hashed.update(block)
    return hashed.hexdigest()


def text_run(*args, **kwargs):
    return subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True,
                          text=True, encoding="utf-8", errors="replace",
                          creationflags=FLAGS, check=True, **kwargs)


def in_wsl(path):
    path = path.resolve()
    require(len(path.drive) == 2 and path.drive[1] == ":", "Expected a Windows drive path")
    return "/mnt/" + path.drive[0].lower() + "/" + "/".join(path.parts[1:])


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def stop(process, seconds=3):
    if process and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=seconds)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=seconds)


def wait_ready(base, process, seconds):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        require(process.poll() is None, "GPU server exited before readiness")
        try:
            with opener.open(base + "/health", timeout=1) as reply:
                health = json.load(reply)
            if health.get("status") == "ok":
                with opener.open(base + "/props", timeout=2) as reply:
                    return health, json.load(reply)
        except (OSError, ValueError):
            pass
        time.sleep(0.3)
    raise TimeoutError("Vulkan server did not become ready")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, help="Clean WSL checkout at the frozen round commit")
    parser.add_argument("--wsl-python", required=True, help="Verified Linux venv Python path")
    parser.add_argument("--expected-commit", required=True, help="Frozen WSL round commit")
    parser.add_argument("--protocol-sha256", required=True, help="Frozen LF-normalized UTF-8 protocol SHA-256")
    parser.add_argument("--check-only", action="store_true", help="Validate local inputs without starting a server")
    args = parser.parse_args()
    model = json.loads((ROOT / "configs/baseline.json").read_bytes())["model"]
    runtime = ASSETS / "llama-win"
    server_exe = runtime / "llama-server.exe"
    weights = ASSETS / model["file"]
    files = {p.name: digest(p) for p in sorted(runtime.iterdir())
             if p.is_file() and (p.suffix.lower() == ".dll" or p == server_exe)}
    require(all(files[k] == PIN[k] for k in ("llama-server.exe", "ggml-vulkan.dll"))
            and digest(weights) == PIN["weights"] == model["sha256"], "Unexpected model or Windows runtime hash")
    runtime_id = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
    version = text_run(str(server_exe), "--version", cwd=runtime, timeout=15)
    version = version.stdout + version.stderr
    require("build 12244, commit d5bbcd1f3" in version, "Unexpected llama.cpp build")
    devices = text_run(str(server_exe), "--list-devices", cwd=runtime, timeout=15)
    devices = devices.stdout + devices.stderr
    require(re.search(r"Vulkan0:\s+NVIDIA GeForce RTX 5060 Laptop GPU", devices) is not None,
            "Vulkan0 is not the RTX 5060 Laptop GPU")

    protocol_text = (ROOT / "configs/local-iter.json").read_text(encoding="utf-8")
    protocol = json.loads(protocol_text)["protocol"]
    require(re.fullmatch(r"[0-9a-f]{40}", args.expected_commit) and
            hashlib.sha256(protocol_text.encode()).hexdigest() == args.protocol_sha256 and
            re.fullmatch(r"r0[345]-[a-z0-9][a-z0-9-]{0,71}", protocol), "Wrong frozen local iteration")
    expected_units = 60
    run_id = f"{protocol}-local-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    session = ROOT / "logs" / run_id
    with socket.socket() as portfinder:
        portfinder.bind(("127.0.0.1", 0))
        port = portfinder.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    ws = ["wsl.exe", "-d", DISTRO, "--exec"]
    child = [args.wsl_python, in_wsl(ROOT / "scripts/run_local_iter_child.py"),
             "--repo", args.repo, "--output", in_wsl(session if args.check_only else session / "run"), "--server", base,
             "--runtime-sha256", runtime_id, "--expected-commit", args.expected_commit,
             "--protocol-sha256", args.protocol_sha256]
    launch = [str(server_exe), "--model", str(weights), "--alias", f"{model['file']}@{model['revision']}",
              "--host", "127.0.0.1", "--port", str(port), "--device", "Vulkan0",
              "--n-gpu-layers", "999", "--fit", "off", "--ctx-size", "8192", "--parallel", "1",
              "--no-context-shift", "--no-cache-prompt", "--threads", "4", "--threads-batch", "4", "--verbosity", "4"]

    def check():
        preflight = text_run(*ws, *child, "--check-only", timeout=80)
        plan = json.loads(preflight.stdout)
        require(plan["model_requests"] == 0 and plan["units"] == expected_units and
                plan["conditions"] == ["A", "B", "SLocal"] and
                plan["commit"] == args.expected_commit and plan["protocol_sha256"] == args.protocol_sha256 and
                plan["seeds"] == [4051, 4052] and plan["tasks"] == 10, "Wrong local no-model preflight")
        return preflight

    if args.check_only:
        print(check().stdout.strip(), flush=True)
        return
    session.mkdir()
    print(f"LOCAL_ITER_LOGS={session}", flush=True)
    (session / "devices.txt").write_text(devices, encoding="utf-8")
    write_json(session / "meta.json", {"run_id": run_id, "scope": "local prompt iteration; not school",
               "protocol": protocol, "protocol_sha256": args.protocol_sha256, "expected_commit": args.expected_commit,
               "seeds": [4051, 4052], "tasks": 10, "conditions": ["A", "B", "SLocal"], "expected_units": expected_units,
               "stage_limit_seconds": None, "retries": 0, "backend": "llama.cpp b12244 Windows Vulkan",
               "device": "Vulkan0 / NVIDIA GeForce RTX 5060 Laptop GPU", "engine": DISTRO,
               "weights_sha256": PIN["weights"], "runtime_sha256": runtime_id, "runtime_files": files,
               "version": version.strip(), "server_argv": launch, "runner_argv": child})
    try:
        preflight = check()
    except subprocess.CalledProcessError as error:
        (session / "preflight-error.txt").write_text((error.stderr or "").replace("\0", ""), encoding="utf-8")
        raise RuntimeError("Local no-model preflight failed; no GPU server was started") from error
    (session / "preflight.json").write_text(preflight.stdout, encoding="utf-8")
    (session / "preflight-stderr.txt").write_text(preflight.stderr.replace("\0", ""), encoding="utf-8")

    process = worker = None
    started = time.monotonic()
    state = "failed_or_interrupted"
    try:
        with (session / "server.log").open("wb", buffering=0) as server_log, \
             (session / "worker.log").open("wb", buffering=0) as worker_log:
            process = subprocess.Popen(launch, cwd=runtime, stdin=subprocess.DEVNULL,
                                       stdout=server_log, stderr=subprocess.STDOUT, creationflags=FLAGS)
            health, props = wait_ready(base, process, 60)
            write_json(session / "health.json", health)
            write_json(session / "props.json", props)
            ready_log = (session / "server.log").read_text(encoding="utf-8", errors="replace")
            offload = re.search(r"offloaded (\d+)/(\d+) layers to GPU", ready_log)
            require(offload and 0 < int(offload[1]) == int(offload[2])
                    and "n_slots = 1, n_ctx_slot = 8192," in ready_log, "Missing Vulkan full-offload/8192 proof")
            print("LOCAL_ITER_READY=Vulkan0; no whole-run wall cap", flush=True)
            worker = subprocess.Popen([*ws, *child],
                                      stdin=subprocess.DEVNULL, stdout=worker_log, stderr=subprocess.STDOUT,
                                      creationflags=FLAGS)
            rc = worker.wait()
            require(rc == 0, f"Local runner stopped with exit={rc}; see worker.log")
            summary = json.loads((session / "run" / "summary.json").read_bytes())
            require(summary["status"] == "complete" and
                    summary["completed_units"] == summary["expected_units"] == expected_units,
                    "Local runner did not persist a complete summary")
            state = "completed"
    finally:
        try:
            stop(worker)
        finally:
            stop(process)
            write_json(session / "launcher-status.json", {"state": state, "elapsed_seconds": time.monotonic() - started,
                       "server_stopped": process is None or process.poll() is not None,
                       "worker_stopped": worker is None or worker.poll() is not None})
    print("LOCAL_ITER_FINISHED", flush=True)


if __name__ == "__main__":
    main()
