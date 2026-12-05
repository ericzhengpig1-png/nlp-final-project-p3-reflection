"""Frozen held-out A/B/C evaluation reusing the existing agent without tuning it."""
import argparse
import hashlib
import json
import platform
import signal
import sys
import time
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.run_baseline import git, reflexion_assets, run_task, sha256
from scripts.run_experiment import AUDIT_FIELDS, COST_KEYS, summarize, write_json
from src.agent.llama_server import LlamaServer
from src.reflection.instructions import reflection_prompt

SEED = 4051
CONDITIONS = ('A', 'B', 'C')
BASELINE_HASH = '5edb6c26f616cec8a76586ced9a9b0681375101f86582de9bac619f1c251ef44'
REGISTRY_HASH = 'badfd3eaccf12cffaeb1d11769bd0f10e60b6c41789d24dd968c07f2d3667da2'
R04_HASH = '7a0104f3d890060f84987040b2c1e35f6297fbc93a07503f754c74490a43ce05'
CANDIDATE = ROOT / 'prompts/reflection_candidates/s_local_short_retry_switch.txt'


def frozen_text(path, expected):
    text = path.read_text(encoding='utf-8')
    if sha256(text.encode()) != expected:
        raise ValueError(f'Frozen input changed: {path}')
    return text


def prepare(pilot=False):
    config = json.loads(frozen_text(ROOT / 'configs/baseline.json', BASELINE_HASH))
    registry = json.loads(frozen_text(ROOT / 'configs/task_registry.json', REGISTRY_HASH))
    candidate = frozen_text(CANDIDATE, R04_HASH).strip()
    if (version('alfworld'), version('textworld')) != ('0.4.2', '1.6.2'):
        raise ValueError('Pinned ALFWorld/TextWorld versions required')
    if len(registry['held_out']) != 30 or len(set(registry['held_out'])) != 30:
        raise ValueError('The original 30-task held-out list is required')
    if set(registry['development']) & set(registry['held_out']):
        raise ValueError('Development/held-out overlap')
    if any('/valid_unseen/' not in t for t in registry['held_out']):
        raise ValueError('Expected the registered valid_unseen held-out tasks')
    tasks = registry['development'][:1] if pilot else registry['held_out']
    assets = reflexion_assets(config)
    probe = reflection_prompt(assets[1], 'preflight scenario', [], candidate, position='before-plan')
    if not probe.endswith(' ' + candidate + '\n\nNew plan:'):
        raise ValueError('R04 instruction is not directly before the final cue')
    games = {t: ROOT / 'data/alfworld' / t / 'game.tw-pddl' for t in tasks}
    for t, game in games.items():
        if not json.loads(game.read_bytes())['solvable']:
            raise ValueError(f'Unsolvable registered task: {t}')
    source_hashes = {str(p.relative_to(ROOT)): sha256(p.read_bytes())
                     for folder in ['scripts', 'src'] for p in sorted((ROOT / folder).rglob('*.py'))}
    frozen = {
        'mode': 'development_pilot' if pilot else 'held_out',
        'upstream_project_commit': git('rev-parse', 'HEAD'),
        'seed': SEED, 'conditions': CONDITIONS, 'task_ids': tasks,
        'baseline_sha256_lf': BASELINE_HASH, 'registry_sha256_lf': REGISTRY_HASH,
        'candidate_sha256_lf': R04_HASH, 'candidate': candidate, 'candidate_position': 'before-plan',
        'config': config, 'source_sha256': source_hashes,
        'game_sha256': {t: sha256(g.read_bytes()) for t, g in games.items()},
    }
    return config, assets, games, frozen


def execute(args):
    config, assets, games, frozen = prepare(args.pilot)
    resumed = []
    recovery = None
    if args.resume_from:
        if args.pilot:
            raise ValueError('A development pilot cannot resume a held-out run')
        old = json.loads((args.resume_from / 'manifest.json').read_bytes())
        old_summary = json.loads((args.resume_from / 'summary.json').read_bytes())
        for key in ('task_ids', 'seed', 'config', 'candidate', 'candidate_position', 'game_sha256'):
            if old[key] != frozen[key]:
                raise ValueError(f'Recovery changed frozen input: {key}')
        for path, expected in old['source_sha256'].items():
            if path.startswith('src/') or path == 'scripts/run_baseline.py':
                if sha256((ROOT / path).read_bytes()) != expected:
                    raise ValueError(f'Recovery changed the agent: {path}')
        resumed = [json.loads(line) for line in (args.resume_from / 'task_results.jsonl').read_text(encoding='utf-8').splitlines()]
        if len(resumed) != old_summary['completed_units'] or old_summary['status'] not in ('failed', 'interrupted'):
            raise ValueError('Resume requires an intact incomplete run')
        if len({(r['task_id'], r['condition']) for r in resumed}) != len(resumed):
            raise ValueError('Duplicate completed recovery units')
        previous_cost = {k: sum(r['cost'][k] for r in resumed) for k in COST_KEYS}
        recovery = {'previous_run': args.resume_from.name, 'previous_status': old_summary['status'],
                    'previous_error': old_summary['error'], 'retained_units': len(resumed),
                    'previous_wall_seconds': old_summary['wall_seconds'],
                    'previous_incomplete_cost': {k: old_summary['all_cost_including_incomplete'][k]-previous_cost[k] for k in COST_KEYS}}
    if args.check_only:
        print(json.dumps({'check': 'passed', 'mode': frozen['mode'], 'tasks': len(games),
                          'units': len(games)*3, 'seed': SEED, 'model_requests': 0}))
        return
    run = ROOT / 'logs' / args.run_id
    run.mkdir(parents=True, exist_ok=False)
    # This manifest is persisted before any model request or held-out outcome.
    manifest = {**frozen, 'recovery': recovery, 'frozen_utc': datetime.now(timezone.utc).isoformat(),
                'python': sys.version, 'platform': platform.platform(),
                'alfworld': version('alfworld'), 'textworld': version('textworld'),
                'runtime': json.loads(args.runtime_manifest.read_bytes()), 'server': args.server}
    if recovery:
        for key in ('device', 'weights_sha256', 'runtime_files', 'gpu'):
            if old['runtime'][key] != manifest['runtime'][key]:
                raise ValueError(f'Recovery changed runtime: {key}')
    write_json(run / 'manifest.json', manifest)
    schedule = []
    for i, task in enumerate(games):
        order = CONDITIONS[i % 3:] + CONDITIONS[:i % 3]
        schedule.extend(dict(seed=SEED, task_id=task, condition=c) for c in order)
    write_json(run / 'schedule.json', schedule)
    results, resets, first_attempts = list(resumed), {}, {}
    retained = {(r['task_id'], r['condition']) for r in resumed}
    for row in resumed:
        ref = first_attempts.setdefault(row['task_id'], row['first_attempt_sha256'])
        if ref != row['first_attempt_sha256'] or not row['first_attempt_matches']:
            raise ValueError('Retained first-attempt mismatch')
    current, audit = {}, []
    cost = dict.fromkeys(COST_KEYS, 0)
    all_cost = {k: sum(r['cost'][k] for r in resumed) for k in COST_KEYS}
    status, error = 'running', None
    started = time.monotonic()
    with (run / 'trace.jsonl').open('x', encoding='utf-8', buffering=1) as trace, \
         (run / 'task_results.jsonl').open('x', encoding='utf-8', buffering=1) as output:
        if recovery:
            for line in (args.resume_from / 'trace.jsonl').open(encoding='utf-8'):
                event = json.loads(line)
                if (event.get('task_id'), event.get('condition')) in retained:
                    trace.write(line)
                    if event['event'] == 'reset':
                        resets[games[event['task_id']]] = event['initial_state_sha256']
            for row in resumed:
                output.write(json.dumps(row, ensure_ascii=False) + '\n')
        def record(event, **fields):
            trace.write(json.dumps({'event': event, **current, **fields}, ensure_ascii=False) + '\n')
            if event == 'model_request':
                cost['model_calls'] += 1
                all_cost['model_calls'] += 1
            if event == 'model_response':
                for key in ('input_tokens', 'output_tokens', 'inference_seconds'):
                    cost[key] += fields[key]
                    all_cost[key] += fields[key]
            if event == 'environment_step':
                cost['env_actions'] += 1
                all_cost['env_actions'] += 1
            if fields.get('attempt') == 1 and event in AUDIT_FIELDS and fields.get('kind') != 'reflection':
                audit.append([event, {k: fields[k] for k in AUDIT_FIELDS[event]}])

        def persist():
            summary = summarize(results, [SEED], len(games), CONDITIONS)
            summary.update(status=status, error=error, mode=frozen['mode'],
                           seed=SEED, conditions=CONDITIONS,
                           completed_units=len(results), expected_units=len(schedule),
                           all_cost_including_incomplete=all_cost,
                           recovery=recovery,
                           wall_seconds=time.monotonic()-started+(recovery['previous_wall_seconds'] if recovery else 0),
                           active_unit=current if status != 'complete' else None)
            if status != 'complete': summary['mean_over_requested_seeds'] = None
            write_json(run / 'summary.json', summary)

        try:
            persist()
            model = LlamaServer(args.server, config['model'], record)
            for current in schedule:
                if (current['task_id'], current['condition']) in retained:
                    continue
                audit = []
                cost = dict.fromkeys(COST_KEYS, 0)
                c = current['condition']
                outcomes = run_task(games[current['task_id']], 'SLocal' if c == 'C' else c,
                                    {**config, 'seed': SEED}, assets, model, record, resets,
                                    reflection_instruction=frozen['candidate'] if c == 'C' else None,
                                    reflection_position='before-plan' if c == 'C' else 'prefix')
                fingerprint = sha256(json.dumps(audit, sort_keys=True).encode())
                ref = first_attempts.setdefault(current['task_id'], fingerprint)
                if fingerprint != ref:
                    raise RuntimeError('First-attempt mismatch across conditions; evaluation stopped')
                row = {**current, 'attempts': outcomes, 'cost': dict(cost),
                       'first_attempt_sha256': fingerprint, 'first_attempt_matches': True}
                results.append(row)
                output.write(json.dumps(row, ensure_ascii=False) + '\n')
                persist()
                print(f"{len(results)}/{len(schedule)} {c} {current['task_id'].split('/')[-1]}: {outcomes}", flush=True)
            status = 'complete'
        except BaseException as exc:
            status = 'interrupted' if isinstance(exc, KeyboardInterrupt) else 'failed'
            error = f'{type(exc).__name__}: {exc}'
            record('run_error', error=error)
            raise
        finally:
            persist()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-only', action='store_true')
    parser.add_argument('--pilot', action='store_true', help='One development task only; never held-out')
    parser.add_argument('--run-id')
    parser.add_argument('--server', default='http://127.0.0.1:18081')
    parser.add_argument('--runtime-manifest', type=Path)
    parser.add_argument('--resume-from', type=Path, help='Retain completed units of an unchanged failed held-out run')
    args = parser.parse_args()
    if not args.check_only:
        if not args.run_id or not args.run_id.replace('-', '').replace('_', '').isascii() or \
           not args.run_id.replace('-', '').replace('_', '').isalnum():
            parser.error('Provide a new ASCII run ID')
        if not args.runtime_manifest or not args.runtime_manifest.is_file():
            parser.error('Provide the actual hardware/runtime manifest')
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt('SIGTERM')))
    execute(args)


if __name__ == '__main__':
    main()
