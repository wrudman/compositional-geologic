"""Verify adaptive native partitions with the unchanged full question pipeline."""
from pathlib import Path
import sys,json,signal,os,tempfile,collections,hashlib,shutil
from unittest.mock import patch
root=Path(__file__).resolve().parent;main=root/'outputs/full_dataset_Dec12';out=root/'outputs/reserved_prototypes_v28_Dec13';out.mkdir(exist_ok=True);sys.path.insert(0,str(main/'code_snapshot'));sys.path.insert(1,str(root))
import generate_full_dataset_Dec12 as G
from constructive_ranked_boundary_v8_Dec13 import make_map as ranked
from constructive_reserved_v28_Dec13 import make_map as extension
from clear_label_placement_v5_Dec13 import label_point
from preflight_candidates_Dec13 import filter_state
G.ROOT=root;G.OUT=out
G.directed=lambda seed,n,tier,r,index:((ranked if r['condition_id']=='C-121' else extension)(seed,n,tier,r,variant=(index//5)%6),'targeted_native_v8')
for name in ['graphs','images']:(out/name).mkdir(exist_ok=True)
plan=json.loads((main/'plan.json').read_text());report=json.loads((main/'batch_report.json').read_text());proofs=json.loads((main/'availability_proofs_Dec13.json').read_text());quota={tuple(x['group']):x['answer_shortfalls'] for x in report['distributions']};contexts=collections.defaultdict(list)
for m in report['missing']:
 r=m['request']
 if r['global_tier']=='complex' and G.tok(G.cell(r)) not in proofs:contexts[r['region_count']].append(r)
original_apply=G.apply_targets;original_store=G.store_assets
G.guide_secondary_axes=lambda*a,**kw:None
def apply(V,requests,targets):
 chosen={}
 for r in requests:
  d=quota.get(G.group(G.cell(r)),{})
  if d:chosen[G.cell(r)]=max(d,key=lambda c:d[c])
 original_apply(V,requests,{G.cell(r):r['_target_category'] for r in requests if r.get('_target_category') is not None})
G.apply_targets=apply
def store(graph,path):
 graph.setdefault('rendering',{})['label_placement']='clearance and padded-glyph proposals; original seeded fallback and unchanged checks'
 return original_store(graph,path)
G.store_assets=store
state=dict(items=[],attempts=[],contexts={},source_imported=True,plan_sha256=plan['plan_sha256'])
if (out/'trial_state.json').exists():state=json.loads((out/'trial_state.json').read_text())
def timeout(*a):raise TimeoutError('per_map_budget')
signal.signal(signal.SIGALRM,timeout)
from plan_live_targets_v11_Dec13 import active,cell
rpt=json.loads((main/'batch_report.json').read_text());qs={tuple(x['group']):x['answer_shortfalls'] for x in rpt['distributions']}
jobs=[]
for m in rpt['missing']:
 r=m['request'];c,p,f,n,tier=G.cell(r)
 if c=='C-120':categories=['"none"'];minimum=int(p)+int(f)+2
 elif c=='C-057' and f==2:categories=['"all"'];minimum=6 if p==2 else int(p)+2
 elif c=='C-099' and p==6 and f in (4,7):categories=['0','1','2','3'];minimum=14 if f==4 else 16
 else:continue
 if n<minimum or n not in (13,14,16,18,19,20):continue
 for category in categories:
  if qs[G.group(G.cell(r))].get(category,0)>0:jobs.append(dict(r,_target_category=category))
# Representative groups across all three priority types, favoring enough background space.
by_type=collections.defaultdict(list)
for r in sorted(jobs,key=lambda r:(-r['region_count'],r['property_level'],r['feature_level'],r['_target_category'])):by_type[r['condition_id']].append(r)
selected=[]
for c in ('C-099','C-057','C-120'):
 seen=set()
 for r in by_type[c]:
  key=(r['property_level'],r['feature_level'],r['global_tier'],r['_target_category'])
  if key in seen:continue
  seen.add(key);selected.append(r)
cases=[(r,j) for r in selected for j in range(2)]
reserved=set();skipped=[]
code=out/'code_snapshot';code.mkdir(exist_ok=True)
for name in ['reserved_native_context_v27_Dec13.py','reserved_exit_core_v27_Dec13.py','reserved_all_core_v27_Dec13.py','reserved_count_core_v27_Dec13.py','protected_padding_v28_Dec13.py','existing_map_padding_v28_Dec13.py','constructive_reserved_v28_Dec13.py','existing_map_padding_v11_Dec13.py','protected_padding_v11_Dec13.py','plan_live_targets_v11_Dec13.py','clear_label_placement_v5_Dec13.py',Path(__file__).name]:shutil.copy2(root/name,code/name)
G.dump(code/'manifest.json',dict(source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in code.glob('*.py')},plan_sha256=plan['plan_sha256'],bounds_changed=False,filters_changed=False))
with tempfile.TemporaryDirectory(prefix='adaptive-v6-') as tmp:
 old=os.getcwd();os.chdir(tmp)
 try:
  for i,(r,j) in enumerate(cases):
   n=r['region_count']
   token=(cell(r),r['_target_category'])
   if token in reserved or not active(r,r['_target_category']):
    skipped.append(dict(setting=list(cell(r)),category=r['_target_category'],reason='already_reserved_or_no_longer_missing'));continue
   before=len(state['items'])
   with patch.object(G.Graph,'smallDist',.04),patch.object(G.Graph,'LetterPointFace',label_point):rec=G.collect_map(state,plan,plan['specifications'],[r],n,r['global_tier'],2840003+5*i,3404)
   rec['target_setting']=r
   for x in state['items'][before:]:
    if cell(x)==cell(r) and x['answer_quota_category']==r['_target_category']:reserved.add(token)
    x['source_provenance']['constructor']='constructive_reserved_v28_Dec13.make_map'
   G.dump(out/'live_skips.json',skipped)
   if (i+1)%8==0:G.dump(out/'trial_state.json',state);print('ADAPTIVE',i+1,'/',len(cases),'items',len(state['items']),'types',len({x['condition_id'] for x in state['items']}),'errors',dict(collections.Counter(x.get('error','valid') for x in state['attempts'])),flush=True)
 finally:os.chdir(old)
G.dump(out/'preflight.json',filter_state(state,out));G.dump(out/'trial_state.json',state);print('DONE',len(cases),len(state['items']),flush=True)
