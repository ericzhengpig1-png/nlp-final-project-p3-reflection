"""Fetch pinned official assets and extract the already registered task files."""
import json
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

from setup_baseline import ROOT, fetch, digest


def main():
    config = json.loads((ROOT / 'configs/baseline.json').read_bytes())
    registry = json.loads((ROOT / 'configs/task_registry.json').read_bytes())
    ds = config['dataset']
    archive = ROOT / 'data' / ds['url'].rsplit('/', 1)[-1]
    fetch(ds['url'], archive, ds['sha256'])
    tasks = registry['development'] + registry['held_out']
    assert len(registry['held_out']) == 30 and len(set(tasks)) == 40
    with ZipFile(archive) as z:
        for task in tasks:
            target = ROOT / 'data/alfworld' / task / 'game.tw-pddl'
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(z.read(task + '/game.tw-pddl'))
    upstream = config['reflexion']
    base = f"https://raw.githubusercontent.com/noahshinn/reflexion/{upstream['commit']}/alfworld_runs"
    for name, expected in upstream['files'].items():
        fetch(base + '/' + name, ROOT / 'data/reflexion' / name, expected)
    model = config['model']
    fetch(f"https://huggingface.co/{model['id']}/resolve/{model['revision']}/{model['file']}",
          ROOT / 'models' / model['file'], model['sha256'])
    with urlopen('https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/b12244', timeout=45) as r:
        release = json.load(r)
    asset = next(a for a in release['assets'] if a['name'] == 'llama-b12244-bin-win-vulkan-x64.zip')
    package = ROOT / 'data' / asset['name']
    fetch(asset['browser_download_url'], package, asset['digest'].removeprefix('sha256:'))
    runtime = ROOT / 'models/llama-win'
    runtime.mkdir(exist_ok=True)
    with ZipFile(package) as z:
        for entry in z.infolist():
            target = (runtime / entry.filename).resolve()
            if not target.is_relative_to(runtime.resolve()):
                raise ValueError('Unsafe runtime archive path')
        z.extractall(runtime)
    print('Pinned model, runtime, upstream prompts and 40 registered games are ready.', flush=True)


if __name__ == '__main__':
    main()
