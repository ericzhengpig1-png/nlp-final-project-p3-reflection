"""Own the local Vulkan server and run one development pilot followed by held-out A/B/C."""
import hashlib
import json
import socket
import subprocess
import time
import urllib.request
import argparse
import ctypes
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON = '/root/p3-heldout-venv/bin/python'
DISTRO = 'Ubuntu-22.04'
HIDDEN = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''): h.update(block)
    return h.hexdigest()


def linux_path(path):
    p = path.resolve()
    return '/mnt/' + p.drive[0].lower() + '/' + '/'.join(p.parts[1:])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--resume-from', type=Path)
    args = parser.parse_args()
    cfg = json.loads((ROOT/'configs/baseline.json').read_bytes())['model']
    runtime = ROOT/'models/llama-win'
    binary = runtime/'llama-server.exe'
    weights = ROOT/'models'/cfg['file']
    if digest(weights) != cfg['sha256']: raise ValueError('Model hash mismatch')
    def read(*args):
        return subprocess.check_output(args, stderr=subprocess.STDOUT, text=True,
                                       encoding='utf-8', errors='replace', creationflags=HIDDEN)
    devices = read(str(binary),'--list-devices')
    device = next(line.strip().split(':',1)[0] for line in devices.splitlines()
                  if 'NVIDIA GeForce RTX 4060 Laptop GPU' in line)
    version = read(str(binary),'--version')
    if 'build 12244, commit d5bbcd1f3' not in version: raise ValueError('Wrong runtime build')
    stamp = 'r04-local-' + datetime.now().strftime('%Y%m%d-%H%M%S')
    control = ROOT/'logs'/('launcher-'+stamp)
    control.mkdir(parents=True,exist_ok=False)
    with socket.socket() as s:
        s.bind(('127.0.0.1',0)); port=s.getsockname()[1]
    base=f'http://127.0.0.1:{port}'
    command=[str(binary),'--model',str(weights),'--alias',f"{cfg['file']}@{cfg['revision']}",
             '--host','127.0.0.1','--port',str(port),'--device',device,'--n-gpu-layers','999',
             '--fit','off','--ctx-size','8192','--parallel','1','--no-context-shift',
             '--no-cache-prompt','--threads','4','--threads-batch','4','--verbosity','4']
    metadata={'started_utc':datetime.now(timezone.utc).isoformat(), 'device':device,
              'device_listing':devices,'version':version,
              'gpu':read('nvidia-smi','--query-gpu=name,driver_version,memory.total','--format=csv,noheader'),
              'weights_sha256':cfg['sha256'],
              'runtime_files':{p.name:digest(p) for p in runtime.iterdir()
                               if p.is_file() and p.suffix.lower() in ('.dll','.exe')},
              'backend':'Windows Vulkan; Ubuntu 22.04 WSL environment',
              'server_argv':command, 'seed':4051,'formal_units':90,'pilot_units':3}
    manifest=control/'runtime.json'
    manifest.write_text(json.dumps(metadata,indent=2),encoding='utf-8')
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    server=None
    state='failed'
    started=time.monotonic()
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
    try:
        with (control/'server.log').open('wb',buffering=0) as log:
            server=subprocess.Popen(command,cwd=runtime,stdin=subprocess.DEVNULL,
                                    stdout=log,stderr=subprocess.STDOUT,creationflags=HIDDEN)
            until=time.monotonic()+90
            while True:
                if server.poll() is not None: raise RuntimeError('Server exited; see server.log')
                try:
                    with opener.open(base+'/health',timeout=2) as r:
                        if json.load(r).get('status')=='ok': break
                except OSError:
                    pass
                if time.monotonic()>until: raise TimeoutError('Server readiness timeout')
                time.sleep(.5)
            server_log=(control/'server.log').read_text(encoding='utf-8',errors='replace')
            if 'offloaded 29/29 layers to GPU' not in server_log:
                # The authoritative check permits the pinned model's actual layer count.
                import re
                offload=re.search(r'offloaded (\d+)/(\d+) layers to GPU',server_log)
                if not offload or int(offload[1])!=int(offload[2]) or int(offload[1])==0:
                    raise RuntimeError('Full GPU offload not established')
            for pilot in (True,False):
                run_id=('pilot-' if pilot else 'heldout-')+stamp
                worker=['wsl','-d',DISTRO,'-u','root','--exec',PYTHON,
                        linux_path(ROOT/'scripts/run_heldout.py'),'--server',base,
                        '--run-id',run_id,'--runtime-manifest',linux_path(manifest)]
                if pilot: worker.append('--pilot')
                elif args.resume_from: worker += ['--resume-from', linux_path(args.resume_from)]
                with (control/('pilot.log' if pilot else 'heldout.log')).open('wb',buffering=0) as output:
                    result=subprocess.run(worker,stdin=subprocess.DEVNULL,stdout=output,
                                          stderr=subprocess.STDOUT,creationflags=HIDDEN)
                if result.returncode: raise RuntimeError(f'{run_id} exited {result.returncode}; inspect its log')
                summary=json.loads((ROOT/'logs'/run_id/'summary.json').read_bytes())
                expected=3 if pilot else 90
                if summary['status']!='complete' or summary['completed_units']!=expected:
                    raise RuntimeError(f'Incomplete {run_id}')
                print(f'{run_id}: complete ({expected} units)',flush=True)
            state='complete'
    finally:
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
        if server and server.poll() is None:
            server.terminate()
            try: server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill();server.wait(timeout=10)
        (control/'launcher_status.json').write_text(json.dumps({
            'status':state,'wall_seconds':time.monotonic()-started,
            'server_stopped':server is None or server.poll() is not None},indent=2),encoding='utf-8')
    print(f'HELDOUT_COMPLETE: {control}',flush=True)


if __name__=='__main__':main()
