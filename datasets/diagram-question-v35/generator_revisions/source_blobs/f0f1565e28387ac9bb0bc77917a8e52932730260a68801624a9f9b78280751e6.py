"""Verify adaptive native partitions with the unchanged full question pipeline."""
from pathlib import Path
import sys,json,signal,os,tempfile,collections,hashlib,shutil,importlib
from unittest.mock import patch
round_index=int(os.environ.get('LIVE_ROUND','0'));root=Path(__file__).resolve().parent;main=root/'outputs/full_dataset_Dec12';out=root/('outputs/sets_bulk_v48_Dec14/round_'+str(round_index));out.mkdir(parents=True,exist_ok=True);sys.path.insert(0,str(main/'code_snapshot'));sys.path.insert(1,str(root))
import generate_full_dataset_Dec12 as G
from constructive_ranked_boundary_v8_Dec13 import make_map as ranked
from constructive_live_portfolio_v14_Dec13 import make_map as extension
from clear_label_placement_v5_Dec13 import label_point
from preflight_candidates_Dec13 import filter_state
G.ROOT=root;G.OUT=out
approved_modules={'constructive_preferred_sets_v47_Dec14','constructive_unequal_sets_v45_Dec14'}
def directed(seed,n,tier,r,index):
 module=r['_recipe_module']
 if module not in approved_modules:raise ValueError('Uncertified constructor')
 return importlib.import_module(module).make_map(seed,n,tier,r,variant=(index//5)%6),'certified_focus_'+module
G.directed=directed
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
from plan_live_targets_v34_Dec13 import active,cell
from plan_live_targets_v34_Dec13 import live
latest,missing,short=live();profiles=json.loads((main/'certified_sets_profiles_v48.json').read_text());covered=set();pending=collections.Counter()
package_paths=[root/'outputs/unequal_sets_review_v45_Dec14/validated_candidates.json',root/'outputs/preferred_sets_review_v47_Dec14/validated_candidates.json']+list(out.parent.glob('round_*/validated_candidates.json'))
for path in package_paths:
 for x in json.loads(path.read_text())['items']:
  token=(cell(x),x['answer_quota_category'])
  if token not in covered and cell(x) in missing:pending[G.group(cell(x)),x['answer_quota_category']]+=1
  covered.add(token)
remaining_demand={(g,c):max(0,count-pending[g,c]) for g,cs in short.items() for c,count in cs.items()};jobs=[]
for m in latest['missing']:
 r=m['request']
 for profile in profiles:
  if not all(r[k]==profile[k] for k in ['condition_id','property_level','feature_level','global_tier']):continue
  category=profile['_target_category'];minimum=10 if profile['_recipe_module']=='constructive_unequal_sets_v45_Dec14' else r['property_level']//2+3
  if r['region_count']<minimum or (cell(r),category) in covered or remaining_demand.get((G.group(cell(r)),category),0)<=0:continue
  jobs.append(dict(request=dict(r,**{k:v for k,v in profile.items() if k.startswith('_')})));break
jobs.sort(key=lambda x:-x['request']['region_count'])
G.dump(out/'planned_jobs.json',jobs)
local_category_reservations=collections.Counter()
cases=[(x['request'],j) for x in jobs for j in range(3)]
ledger_path=out.parent/'failure_ledger.json';failure_ledger=json.loads(ledger_path.read_text()) if ledger_path.exists() else {}
def ledger_key(r):return json.dumps([*cell(r),r['_target_category'],r['_recipe_module']],separators=(',',':'))
reserved=set();skipped=[]
code=out/'code_snapshot';code.mkdir(exist_ok=True)
for name in ['constructive_preferred_sets_v47_Dec14.py','constructive_unequal_sets_v45_Dec14.py','existing_map_padding_v45_Dec14.py','protected_padding_v45_Dec14.py','existing_map_padding_v42_Dec14.py','protected_padding_v42_Dec14.py','constructive_ranked_ring_v31_Dec13.py','constructive_ranked_ring_v32_Dec13.py','constructive_point_ring_core_v33_Dec13.py','constructive_point_ring_v33_Dec13.py','constructive_reserved_v28_Dec13.py','reserved_native_context_v27_Dec13.py','reserved_exit_core_v27_Dec13.py','reserved_all_core_v27_Dec13.py','reserved_count_core_v27_Dec13.py','existing_map_padding_v28_Dec13.py','protected_padding_v28_Dec13.py','constructive_frontload_v22_Dec13.py','constructive_frontload_v25_Dec13.py','protected_padding_v25_Dec13.py','existing_map_padding_v25_Dec13.py','constructive_ranked_boundary_v23_Dec13.py','constructive_large_exit_core_v18_Dec13.py','constructive_exit_caps_v18_Dec13.py','constructive_all_two_v19_Dec13.py','constructive_answer_three_v20_Dec13.py','constructive_two_hub_v12_Dec13.py','constructive_bridge_v13_Dec13.py','constructive_live_portfolio_v14_Dec13.py','existing_map_padding_v11_Dec13.py','protected_padding_v11_Dec13.py','plan_live_targets_v34_Dec13.py','clear_label_placement_v5_Dec13.py',Path(__file__).name]:shutil.copy2(root/name,code/name)
shutil.copy2(main/'certified_focus_profiles_v34.json',code/'certified_focus_profiles_v34.json')
G.dump(code/'manifest.json',dict(source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in code.glob('*.py')},plan_sha256=plan['plan_sha256'],bounds_changed=False,filters_changed=False))
with tempfile.TemporaryDirectory(prefix='adaptive-v6-') as tmp:
 old=os.getcwd();os.chdir(tmp)
 try:
  for i,(r,j) in enumerate(cases):
   n=r['region_count']
   token=(cell(r),r['_target_category'])
   if failure_ledger.get(ledger_key(r),0)>=4 or token in reserved or local_category_reservations[G.group(cell(r)),r['_target_category']]>=remaining_demand.get((G.group(cell(r)),r['_target_category']),999) or not active(r,r['_target_category']):
    skipped.append(dict(setting=list(cell(r)),category=r['_target_category'],reason='already_reserved_or_no_longer_missing'));continue
   before=len(state['items'])
   with patch.object(G.Graph,'smallDist',.04),patch.object(G.Graph,'LetterPointFace',label_point):rec=G.collect_map(state,plan,plan['specifications'],[r],n,r['global_tier'],4840003+round_index*10000+5*i,3421)
   rec['target_setting']=r
   for x in state['items'][before:]:
    if cell(x)==cell(r) and x['answer_quota_category']==r['_target_category']:
     if token not in reserved:local_category_reservations[G.group(cell(r)),r['_target_category']]+=1
     reserved.add(token)
    x['source_provenance']['constructor']=r['_recipe_module']+'.make_map'
   G.dump(out/'live_skips.json',skipped)
   if (i+1)%8==0:G.dump(out/'trial_state.json',state);print('ADAPTIVE',i+1,'/',len(cases),'items',len(state['items']),'types',len({x['condition_id'] for x in state['items']}),'errors',dict(collections.Counter(x.get('error','valid') for x in state['attempts'])),flush=True)
 finally:os.chdir(old)
G.dump(out/'preflight.json',filter_state(state,out));G.dump(out/'trial_state.json',state);print('DONE',len(cases),len(state['items']),flush=True)
