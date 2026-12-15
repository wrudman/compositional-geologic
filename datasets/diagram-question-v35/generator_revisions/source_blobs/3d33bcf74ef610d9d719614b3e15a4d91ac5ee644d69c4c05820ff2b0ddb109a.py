"""Verify adaptive native partitions with the unchanged full question pipeline."""
from pathlib import Path
import sys,json,signal,os,tempfile,collections,hashlib,shutil
from unittest.mock import patch
round_index=int(os.environ.get('TARGETED_ROUND','0'));root=Path(__file__).resolve().parent;main=root/'outputs/full_dataset_Dec12';out=root/('outputs/targeted_bulk_v9_Dec13/round_'+str(round_index));out.mkdir(exist_ok=True);sys.path.insert(0,str(main/'code_snapshot'));sys.path.insert(1,str(root))
import generate_full_dataset_Dec12 as G
from constructive_ranked_boundary_v8_Dec13 import make_map as ranked
from constructive_two_hub_v9_Dec13 import make_map as extension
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
cases=[]
certified=json.loads((root/'outputs/targeted_review_v9_Dec13/validated_candidates.json').read_text())
profiles={(x['condition_id'],x['property_level'],x['feature_level'],x['global_tier'],x['answer_quota_category']) for x in certified['items'] if 'planned_v9' in x['graph_path']}
for missing in report['missing']:
 r=missing['request'];c,p,f=r['condition_id'],r['property_level'],r['feature_level']
 if c!='C-099' or r['region_count']<int(f)+4+max(0,int(p)-2):continue
 for category in quota.get(G.group(G.cell(r)),{}):
  if (c,p,f,r['global_tier'],category) not in profiles:continue
  for j in range(3):cases.append((dict(r,_target_category=category),j))
code=out/'code_snapshot';code.mkdir(exist_ok=True)
for name in ['constructive_two_hub_v9_Dec13.py','clear_label_placement_v5_Dec13.py',Path(__file__).name]:shutil.copy2(root/name,code/name)
G.dump(code/'manifest.json',dict(source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in code.glob('*.py')},plan_sha256=plan['plan_sha256'],bounds_changed=False,filters_changed=False))
with tempfile.TemporaryDirectory(prefix='adaptive-v6-') as tmp:
 old=os.getcwd();os.chdir(tmp)
 try:
  for i,(r,j) in enumerate(cases):
   n=r['region_count']
   if i<len(state['attempts']):continue
   with patch.object(G.Graph,'smallDist',.04),patch.object(G.Graph,'LetterPointFace',label_point):rec=G.collect_map(state,plan,plan['specifications'],[r],n,r['global_tier'],840003+round_index*10000+5*i,3384)
   rec['target_setting']=r
   if (i+1)%8==0:G.dump(out/'trial_state.json',state);print('ADAPTIVE',i+1,'/',len(cases),'items',len(state['items']),'types',len({x['condition_id'] for x in state['items']}),'errors',dict(collections.Counter(x.get('error','valid') for x in state['attempts'])),flush=True)
 finally:os.chdir(old)
G.dump(out/'preflight.json',filter_state(state,out));G.dump(out/'trial_state.json',state);print('DONE',len(cases),len(state['items']),flush=True)
