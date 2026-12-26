"""Run from the root of mlx-model-bench at 7b9ba9983395 with Python 3.12.
Uses public records only. Does not call model servers or access private logs.
"""
import csv
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
from statistics import mean
import subprocess
import sys

from experimental.industrial.study import controls, schedule
from experimental.industrial.cases import cases

if not __debug__:
    raise SystemExit("Run without -O so assertions are active.")

def rows(name):
    with open('results/wosr-audit/'+name+'.csv', newline='') as f:
        return list(csv.DictReader(f))

runs = rows('runs')
done = [r for r in runs if r['status']=='done']
assert (len(runs),len(done))==(72,48)
assert all(r['official']==r['strict'] for r in done)
assert sum(r['scenario']=='3' for r in done)==14
assert all(r['official']=='False' for r in done if r['scenario']=='3')
probes = rows('controls')
assert len(probes)==27 and sum(x['strict']=='True' for x in probes)==5
assert sum(x['official']=='True' and x['strict']=='False' for x in probes)==12
assert all(x['official']=='True' for x in probes if x['strict']=='True')
for model,n in [('minicpm5-2b',3),('lfm2.5-8b-a1b',9)]:
    group=[r for r in runs if r['round']=='2' and r['agent']=='stirrup_no_code' and r['model']==model]
    assert (len(group),sum(r['status']=='done' for r in group),sum(r['official']=='True' for r in group),sum(r['finish']=='consistent' for r in group))==(9,n,3,3)
matched=json.loads(Path('paper/aaai27-b2/review-20261221/matched.json').read_text())
assert len(matched)==18 and sum(x['passed'] is True for x in matched)==6
assert [x['run_id'] for x in matched if x['status']=='timeout']==['stirrup_no_code_3']*3
print('Pilot and evaluator records agree.')
subprocess.run([sys.executable,'audit_p3_numeric.py','--check'],check=True)
paths=list(Path('results').glob('*/p3/*-results.json'))
assert len(paths)==12
perfect=0
for f in paths:
    data=json.loads(f.read_text())['accuracy_runs']
    perfect+=sum(x['passed'] for x in data if x['category']=='function_call')==10
    if f.as_posix().endswith('lfm2.5-8b-a1b/p3/mlx-4bit-results.json'):
        failed=[x for x in data if x['category']=='arithmetic_ml' and not x['passed']]
        assert len(failed)==8 and all(re.fullmatch(r'\\boxed\{[0-9.]+\}',x['response']) for x in failed)
assert perfect==11
plan=list(schedule(False))
assert len(plan)==504 and controls()==99
positions=defaultdict(list)
for i,x in enumerate(plan):
    positions[x['model'],x['case'],x['arm']].append(i%3)
assert len(positions)==168 and all(sorted(p)==[0,1,2] for p in positions.values())
print('504 slots, 99 scripted controls, all arm positions balanced.')
for c in cases():
    if c.family not in ('telemetry','long'): continue
    order,=[r for r in c.orders if r['work_order']==c.work_order and r['site']==c.site]
    asset,=[r for r in c.assets if r['asset_id']==order['asset_id'] and r['site']==c.site]
    sensor=asset['asset']+' '+order['measurement']
    series=sorted((r['timestamp'],r[sensor]) for r in c.history if r['asset_id']==asset['asset'] and r.get(sensor) is not None)
    assert c.gold==dict(work_order=c.work_order,asset=asset['asset'],sensor=sensor,observations=len(series),start=series[0][0],end=series[-1][0],n_anomalies=sum(v>c.threshold for _,v in series))
print('All ten telemetry and long-history keys agree with independent joins and threshold counts.')
report=Path('experimental/industrial/RESULTS.md').read_text()
pairs=re.findall(r'^\| (\d{4}) \| (\d) → (\d) \| (\d) → (\d) \|',report,re.M)
assert len(pairs)==6 and {x[0] for x in pairs}=={c.work_order for c in cases() if c.family=='telemetry'}
for i,expected in [(1,(3,15,66.7,60,80)),(3,(12,15,16.7,6.7,26.7))]:
    a=[int(x[i]) for x in pairs]
    b=[int(x[i+1]) for x in pairs]
    delta=[(y-x)*100/3 for x,y in zip(a,b)]
    loo=[mean(delta[:k]+delta[k+1:]) for k in range(6)]
    result=(sum(a),sum(b),round(mean(delta),1),round(min(loo),1),round(max(loo),1))
    assert result==expected
    print('Base, extended, change, leave-one-out extremes:',result)
print('Public summary checks complete.')

# Audit the saved answers independently of their aggregate table.
from aob.wosr import compare, controls as contract_controls
from statistics import median
from fractions import Fraction

ref=json.loads(Path('results/wosr-audit/reference.json').read_text())
gold={'1':2, '2':1, '3':ref['reference']}
corrected={**gold['3'],'end':ref['projected']['end']}
assert ref['projected']['after_reference_end']==435
assert ref['projected']['observations']==2876
probe_index={p['case']:p for p in probes}
for name,scenario,answer,expected in contract_controls(gold['3']):
    assert compare(answer,gold[scenario])[0]==expected==(probe_index[name]['strict']=='True')
trajectories=defaultdict(list)
for row in done:
    base='aob-pilot' if row['round']=='1' else 'aob-pilot-r2'
    s=row['scenario']
    path=Path('results',base,row['model'],row['session'],'trajectories',row['agent']+'_'+s+'.json')
    trace=json.loads(path.read_text())
    assert trace['scenario_id']==s
    answer=trace['answer']
    assert compare(answer,gold[s])[0]==(row['official']=='True')
    if s=='3': assert not compare(answer,corrected)[0]
    turns=trace['trajectory']['turns']
    if row['agent']!='stirrup_no_code':continue
    calls=[c for t in turns for c in t['tool_calls']]
    finishes=[c for c in calls if c['name']=='finish']
    if row['finish']=='consistent':
        assert len(finishes)==1 and finishes[0] is turns[-1]['tool_calls'][-1]
        assert finishes[0]['input']['answer']==finishes[0]['output']==answer
    else: assert not finishes
    if row['round']=='2' and row['model']=='lfm2.5-8b-a1b':
        trajectories[s].append([(t['text'],[(c['name'],c['input'],c['output']) for c in t['tool_calls']]) for t in turns])
        if s=='3':
            ans=json.loads(answer)
            orders=[x for c in calls if c['name']=='wo__list_workorders' for x in json.loads(c['output'])['work_orders']]
            order,=[x for x in orders if x['wonum']==ans['work_order']]
            assert ans['start']==order['targstartdate']=='2020-04-29T08:00:00+00:00'
            assert 'end' not in ans and ans['observations']==1 and ans['anomalies_found'] is False
            assert not any(c['name'].startswith(('tsfm__','iot__history')) for c in calls)
assert len(trajectories)==3 and all(len(v)==3 and v[0]==v[1]==v[2] for v in trajectories.values())
print('All 48 strict regrades agree with recorded historical verdicts. Correcting end alone changes none.')
print('All three LFM sensor reports omit end and give the work order target start.')
# Timing values from published per-session medians (rounded to three decimals).
def medians(tag):
    text=Path('results/replicated',tag,'REPLICATED_STUDY.md').read_text().split('## Each independent session')[1]
    obs=defaultdict(list)
    for line in text.splitlines():
        if not re.match(r'^\| [1-5] / [1-4] \|',line):continue
        row=[s.strip() for s in line.split('|')[1:-1]]
        obs[row[1].split()[0],row[2]].append(float(row[5].split()[0]))
    assert len(obs)==12 and all(len(v)==5 for v in obs.values())
    return {k:median(v) for k,v in obs.items()}
october=medians('m4-4bit-20261029')
december=medians('m4-4bit-clean-20261202')
gap=max(abs(october[k]/v-1) for k,v in december.items())
assert gap<0.023
print('Maximum response-end difference relative to December: %.3f%%'%(gap*100))

# These results use the public summary, not private outcomes.
counts=[]
for line in report.splitlines():
    if re.match(r'^\| Count \| [0-9]{4} \|',line):
        counts.append(round(float(line.split('|')[3].replace('−','-'))*3/100))
telemetry=[int(x[2])-int(x[1]) for x in pairs]
assert len(counts)==len(telemetry)==6 and sum(counts)==-6 and sum(telemetry)==12
ties=[Fraction(-(sum(counts)-c),sum(telemetry)-t-(sum(counts)-c)) for t in telemetry for c in counts]
assert len(ties)==36 and (min(ties),max(ties))==(Fraction(1,5),Fraction(2,5))
print('All 36 paired family omissions:',Counter(ties))
status=re.search(r'^\| Long \| 0 / 0 \| 0 / 0 \| (\d+) / (\d+) \|',report,re.M)
long=re.search(r'^\| Long \| LFM2.5-8B-A1B \| (\d+)/12 → (\d+)/12',report,re.M)
base,extended=map(int,long.groups())
u,v=map(int,status.groups())
assert (extended-base-u,extended-base+v)==(-8,8)
print('Long verified-success bounds: -8/12 to +8/12.')
# Reconstruct the manuscript's family table using only published numerators.
# Strict answers and verified answers coincide for both tool menus in this batch.
answers=report.split('### Strict passes among finished answers')[1].split('### Long series')[0]
expected={'Telemetry':(0,3,15,0,12,15), 'Count':(0,6,0,0,12,13),
          'Identity':(0,9,9,0,14,13), 'Abstain':(3,0,0,6,1,0), 'Long':(0,0,0,0,0,1)}
for family,values in expected.items():
    nums=[]
    for name in ['MiniCPM5-2B','LFM2.5-8B-A1B']:
        line,=[l for l in answers.splitlines() if l.startswith(f'| {family} | {name} |')]
        nums.extend(0 if col.strip()=='none finished' else int(col.strip().split('/')[0]) for col in line.split('|')[3:6])
    assert tuple(nums)==values
print('All 30 family-table numerators match the published summary.')

# Reconcile all 504 public attempts with both graders and Tables 3-5.
from experimental.industrial import agent, dataset, reference_grader
from experimental.industrial.cases import cases as all_cases

dataset.verify()
folder=dataset.EVIDENCE
records=[json.loads(line) for line in (folder/'attempts.jsonl').read_text().splitlines()]
fixtures=json.loads((folder/'fixtures.json').read_text())
keys={c.id:c.gold for c in all_cases()}
grades=reference_grader.grade_all(records,fixtures)
assert len(records)==len(grades)==504
assert all(not g['problems'] and all(g[k]==r[k] for k in ('strict','verified','target'))
           for r,g in zip(records,grades))
assert Counter((r['model'],r['family']) for r,g in zip(records,grades) if g['rule_dependent'])=={('lfm2.5-8b-a1b','telemetry'):6}
assert sum(r['status']=='timeout' for r in records)==16
for family,values in expected.items():
    observed=[]
    for model in ['minicpm5-2b','lfm2.5-8b-a1b']:
        for arm in ['direct','raw','repaired']:
            subset=[r for r in records if (r['family'],r['model'],r['arm'])==(family.lower(),model,arm)]
            assert len(subset)==(12 if family=='Long' else 18)
            observed.append(sum(r['strict' if arm=='direct' else 'verified'] for r in subset))
    assert tuple(observed)==values
for case,*cells in pairs:
    actual=[sum(r['verified'] for r in records if (r['case'],r['model'],r['arm'])==('case-'+case,model,arm))
            for model in ['minicpm5-2b','lfm2.5-8b-a1b'] for arm in ['raw','repaired']]
    assert actual==list(map(int,cells))
zero=defaultdict(Counter)
positive=[]
cache=[]
for r in records:
    if r['model'].startswith('lfm'):
        cache.extend(e['usage']['prompt_tokens_details']['cached_tokens'] for e in r['events'])
    if r['status']=='timeout':
        assert any('page_sha256' in e.get('result',{}) for e in r['events'])
    for e in r['events']:
        a=agent.action_of(e)
        if a and a['tool']=='history': assert not a.get('cursor')
    if r['family']!='telemetry' or r['arm']=='direct' or r['status']!='finished': continue
    a=agent.action_of(r['events'][-1])
    if str(a.get('n_anomalies'))!='0': continue
    counts=zero[r['model'],r['arm']]
    gold=keys[r['case']]
    inspections=[e['result'] for e in r['events'] if 'n_anomalies' in e.get('result',{})]
    target=[s for s in inspections if (s['asset'],s['sensor'])==(gold['asset'],gold['sensor'])]
    if r['verified']:
        assert target and all(s['n_anomalies']==0 for s in target)
        counts['verified']+=1
    elif not inspections: counts['none']+=1
    elif not target: counts['other']+=1
    else:
        assert all(s['n_anomalies']>0 for s in target)
        assert a['sensor']==gold['sensor'] and a['asset']==gold['asset']
        counts['contradiction']+=1
        positive.append((r['case'],target[-1]['n_anomalies']))
assert sorted(positive)==[('case-7341',1),('case-8620',3)]
assert len(cache)==736 and set(cache)=={0}
for model,arm,expected_row in [('minicpm5-2b','raw',[3,14,0,0]),('minicpm5-2b','repaired',[6,0,0,0]),
                              ('lfm2.5-8b-a1b','raw',[4,2,1,0]),('lfm2.5-8b-a1b','repaired',[6,0,0,2])]:
    c=zero[model,arm]
    assert [c[k] for k in ('verified','none','other','contradiction')]==expected_row
    print(model,arm,sum(c.values()),dict(c))
# Claims about formats and empty reports that the family totals hide.
gold=lambda r: keys[r['case']]
direct_objects=Counter((r['model'],r['case']) for r in records if r['arm']=='direct' and r['family']=='count'
                       and re.sub(r'\s','',r['events'][-1]['text'])=='{"count":%d}'%gold(r))
assert direct_objects=={('minicpm5-2b','case-5180'):3,('lfm2.5-8b-a1b','case-5180'):3}
def text_answers(r):
    for e in r['events']:
        if e['text'].lstrip().startswith('{'):
            try: value=json.loads(e['text'])
            except ValueError: continue
            yield value.get('arguments',value)
in_text=Counter((r['family'],r['arm']) for r in records if r['arm']!='direct' and not r['strict']
                and any(a==(dict(count=gold(r)) if r['family']=='count' else gold(r)) for a in text_answers(r)))
assert in_text=={(f,a):n for f,n in [('abstain',3),('telemetry',1),('count',1)] for a in ('raw','repaired')}
empty=Counter()
for r in records:
    if r['family'] in ('telemetry','long') and r['arm']!='direct' and r['status']=='finished':
        a=agent.action_of(r['events'][-1])
        empty[r['family'],r['model'],r['arm']]+=str(a.get('observations'))==str(a.get('n_anomalies'))=='0'
assert [empty[f,'minicpm5-2b',a] for f in ('telemetry','long') for a in ('raw','repaired')]==[14,0,12,9]
assert [empty['telemetry','lfm2.5-8b-a1b',a] for a in ('raw','repaired')]==[2,0]
print('Direct count formats, answers left in text and empty reports match.')
print('504/504 grader agreement. Tables 3, 4 and 5 match attempt-level data.')
