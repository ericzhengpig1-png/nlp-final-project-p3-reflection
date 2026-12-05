"""Verify a completed held-out run and export descriptive results and vector charts."""
from pathlib import Path
import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
import zipfile


def analyze(run):
    manifest=json.loads((run/'manifest.json').read_bytes())
    summary=json.loads((run/'summary.json').read_bytes())
    rows=[json.loads(s) for s in (run/'task_results.jsonl').read_text(encoding='utf-8').splitlines()]
    conditions=['A','B','C']
    tasks=manifest['task_ids']
    assert manifest['mode']=='held_out' and summary['status']=='complete'
    assert len(tasks)==30 and len(set(tasks))==30
    assert summary['completed_units']==summary['expected_units']==len(rows)==90
    expected={(t,c) for t in tasks for c in conditions}
    assert {(r['task_id'],r['condition']) for r in rows}==expected
    assert len({(r['task_id'],r['condition']) for r in rows})==90
    for task in tasks:
        group=[r for r in rows if r['task_id']==task]
        assert len({r['first_attempt_sha256'] for r in group})==1
        assert all(r['first_attempt_matches'] and 1<=len(r['attempts'])<=3 for r in group)
    counts={c:Counter() for c in conditions}
    memory=defaultdict(list)
    reset_hashes={}
    events=Counter()
    for line in (run/'trace.jsonl').open(encoding='utf-8'):
        r=json.loads(line);event=r['event'];events[event]+=1
        if 'condition' not in r:continue
        c=r['condition'];key=(r['task_id'],c)
        if event=='model_request':
            counts[c]['model_calls']+=1
            if c=='C' and r['kind']=='reflection':
                assert r['prompt'].endswith(' '+manifest['candidate']+'\n\nNew plan:')
        if event=='model_response':
            for k in ('input_tokens','output_tokens','inference_seconds'):counts[c][k]+=r[k]
            assert not r['truncated']
        if event=='reset':
            assert r['memory']==memory[key][-3:]
            assert c!='A' or r['memory']==[]
            reference=reset_hashes.setdefault(r['task_id'],r['initial_state_sha256'])
            assert reference==r['initial_state_sha256']==r['expected_state_sha256']
        if event=='reflection':memory[key].append(r['text'])
        if event=='attempt_end':assert r['env_actions']<=30 and r['policy_turns']<=49
    assert events['model_request']==events['model_response']
    assert not events['run_error']
    result=[]
    for c in conditions:
        group=[r for r in rows if r['condition']==c]
        first=sum(r['attempts'][0] for r in group)
        total=sum(any(r['attempts']) for r in group)
        failed=30-first
        recovered=sum(not r['attempts'][0] and any(r['attempts'][1:]) for r in group)
        s=summary['per_seed'][str(manifest['seed'])][c]
        assert (first,total,failed,recovered)==(s['first_successes'],s['total_successes'],s['initial_failures'],s['recovered'])
        for k,v in counts[c].items():assert abs(s[k]-v)<1e-5,(c,k)
        result.append(dict(condition=c,tasks=30,first_successes=first,successes_by_attempt_3=total,
                           initially_failed=failed,recovered=recovered,
                           first_success_rate=first/30,success_rate_by_attempt_3=total/30,
                           recovery_rate=recovered/failed if failed else None,
                           model_calls=s['model_calls'],input_tokens=s['input_tokens'],
                           output_tokens=s['output_tokens'],backend_inference_seconds=s['inference_seconds']))
    out=run/'verified_results';out.mkdir(exist_ok=True)
    with (out/'heldout_results.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(result[0]));w.writeheader();w.writerows(result)
    final={'status':'verified_complete','run_id':run.name,'seed':manifest['seed'],'tasks':tasks,
           'conditions':result,'pairwise':summary['paired'][str(manifest['seed'])],
           'formal_wall_seconds':summary['wall_seconds'],'event_counts':dict(events),
           'recovery':manifest.get('recovery'),
           'candidate':'R04, unchanged instruction immediately before New plan cue',
           'hardware':manifest['runtime']['gpu'].strip(),
           'note':'One fixed seed; descriptive paired results on 30 held-out tasks. Backend inference time is not GPU kernel time.'}
    (out/'heldout_results.json').write_text(json.dumps(final,indent=2),encoding='utf-8')
    plot(result,out)
    text=['FORMAL HELD-OUT EVALUATION','',f"Run: {run.name}",f"Seed: {manifest['seed']}",
          '30 registered valid_unseen tasks; A/B/C; R04 frozen before evaluation.',
          'All 90 units complete. First attempts match across conditions for each task.','']
    for r in result:
        text.append(f"{r['condition']}: first attempt {r['first_successes']}/30; by attempt 3 {r['successes_by_attempt_3']}/30; recovery {r['recovered']}/{r['initially_failed']}; calls {r['model_calls']}; input/output tokens {r['input_tokens']}/{r['output_tokens']}; backend seconds {r['backend_inference_seconds']:.2f}.")
    text+=['',f"Formal wall time: {summary['wall_seconds']/60:.2f} minutes.",
           'Backend inference seconds include prompt processing and generation. They are distinct from service wall time or GPU kernel time.',
           'All prompts, model configuration, task IDs and source hashes are stored in manifest.json.',
           'No prompt or task changes were made in response to held-out outcomes.']
    if manifest.get('recovery'):
        text+=['', 'TECHNICAL RECOVERY', json.dumps(manifest['recovery'],indent=2),
               'The 90-unit table contains valid completed units only. The interrupted unit was restarted from its original state; its wasted cost is separately preserved above.']
    (out/'RESULTS.txt').write_text('\n'.join(text)+'\n',encoding='utf-8')
    with zipfile.ZipFile(out/'heldout_summary_package.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in out.iterdir():
            if p.is_file() and p.suffix!='.zip':z.write(p,p.name)
        for name in ['manifest.json','summary.json','schedule.json','task_results.jsonl']:
            z.write(run/name,name)
    return final,out


def plot(rows,out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    plt.rcParams.update({'font.family':'Arial','svg.fonttype':'none','pdf.fonttype':42,'font.size':13})
    fig,axes=plt.subplots(1,2,figsize=(13,5.8))
    fig.subplots_adjust(top=.75,bottom=.22,wspace=.32)
    fig.text(.07,.93,'Frozen R04 on 30 held-out tasks',fontsize=23,fontweight='bold',color='#15364B')
    fig.text(.07,.87,'A: no reflection   B: original reflection   C: R04   |   Seed 4051',color='#57758A')
    colors=['#A7B9C5','#57758A','#168573'];x=np.arange(3)
    first=[r['first_successes'] for r in rows]
    recovered=[r['recovered'] for r in rows]
    ax=axes[0]
    ax.bar(x,first,color=colors,alpha=.4,label='First-attempt success')
    bars=ax.bar(x,recovered,bottom=first,color=colors,label='Recovered on retry')
    ax.bar_label(bars,labels=[f"{r['successes_by_attempt_3']}/30" for r in rows],padding=6)
    ax.set_xticks(x,['A','B','C (R04)']);ax.set_ylim(0,30)
    ax.set_ylabel('Tasks solved');ax.set_title('Success within three attempts')
    ax.legend(loc='upper center',bbox_to_anchor=(.5,-.13),ncol=1,frameon=False,fontsize=10)
    ax=axes[1]
    rates=[100*r['recovered']/r['initially_failed'] if r['initially_failed'] else 0 for r in rows]
    bars=ax.bar(x,rates,color=colors)
    ax.bar_label(bars,labels=[f"{r['recovered']}/{r['initially_failed']}" for r in rows],padding=6)
    ax.set_xticks(x,['A','B','C (R04)']);ax.set_ylim(0,100)
    ax.set_ylabel('Recovery among initial failures (%)');ax.set_title('Recovery after initial failure')
    for ax in axes:
        ax.spines[['top','right']].set_visible(False);ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True)
    fig.text(.07,.055,'Counts and denominators are shown explicitly. One fixed held-out evaluation; no post-evaluation prompt tuning.',fontsize=10,color='#57758A')
    for ext in ['png','svg','pdf']:fig.savefig(out/f'heldout_results.{ext}',dpi=220,facecolor='white')
    plt.close(fig)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run',type=Path)
    args=parser.parse_args()
    result,out=analyze(args.run.resolve())
    print(json.dumps({'status':result['status'],'conditions':result['conditions'],'output':str(out)},ensure_ascii=False))
