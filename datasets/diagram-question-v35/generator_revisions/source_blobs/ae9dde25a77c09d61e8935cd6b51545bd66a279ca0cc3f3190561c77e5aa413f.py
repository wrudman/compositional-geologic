"""Verify adaptive native partitions with the unchanged full question pipeline."""
from pathlib import Path
import sys,json,signal,os,tempfile,collections,hashlib,shutil,importlib
from unittest.mock import patch
round_index=0;root=Path(__file__).resolve().parent;main=root/'outputs/full_dataset_Dec12';out=root/('outputs/frontload_prototypes_v25_Dec13/round_'+str(round_index));out.mkdir(parents=True,exist_ok=True);sys.path.insert(0,str(main/'code_snapshot'));sys.path.insert(1,str(root))
import generate_full_dataset_Dec12 as G
from constructive_ranked_boundary_v8_Dec13 import make_map as ranked
from constructive_live_portfolio_v14_Dec13 import make_map as extension
from clear_label_placement_v5_Dec13 import label_point
from preflight_candidates_Dec13 import filter_state
G.ROOT=root;G.OUT=out
approved_modules={'constructive_frontload_v25_Dec13'}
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
from plan_live_targets_v21_Dec13 import active,cell
from plan_live_targets_v21_Dec13 import live
latest,missing,short=live()
target_plan=json.loads((main/'exploration_targets_v22.json').read_text());jobs=target_plan['jobs']
for job in jobs:
 job['request']['_recipe_module']='constructive_frontload_v25_Dec13'
 if job['request']['_base_recipe_module']=='constructive_answer_three_v20_Dec13' and job['request']['global_tier']=='complex':job['request']['_base_recipe_module']='constructive_controlled_detail_v24_Dec13'
diag=json.loads((main/'remaining_diagnosis_v22.json').read_text());no_candidate={tuple(x['setting']) for x in diag['settings'] if x['reason']=='no_candidate'}
for m in latest['missing']:
 r=m['request'];c,p,f,n,t=G.cell(r)
 if G.cell(r) not in no_candidate:continue
 if c=='C-102' and n>=int(p)//2+4 and short[G.group(G.cell(r))].get('"No"',0)>0:
  jobs.append(dict(request=dict(r,_target_category='"No"',_recipe_module='constructive_frontload_v25_Dec13',_base_recipe_module='constructive_neighbor_sets_v10_Dec13'),category='"No"',missing_category_count=short[G.group(G.cell(r))]['"No"']))
 if c=='C-121' and p in (4,6) and n>=int(p)+1:
  jobs.append(dict(request=dict(r,_target_category=None,_recipe_module='constructive_frontload_v25_Dec13',_base_recipe_module='constructive_ranked_boundary_v23_Dec13'),category=None,missing_category_count=1))
# Cover different workload/category groups before taking more N values in a group.
by_type=collections.defaultdict(list)
for job in sorted(jobs,key=lambda x:(-x['request']['region_count'],-x['missing_category_count'])):by_type[job['request']['condition_id']].append(job)
selected=[];seen_profiles=set()
for pass_index in range(2):
 for cid in ['C-099','C-057','C-120','C-102','C-121']:
  count=0
  for job in by_type[cid]:
   r=job['request'];key=(cid,r['property_level'],r['feature_level'],r['global_tier'],job['category'],r['_base_recipe_module'])
   if key in seen_profiles or job in selected:continue
   selected.append(job);seen_profiles.add(key);count+=1
   if count>=6:break
jobs=selected
remaining_demand={(tuple(x['group']),x['category']):x['count'] for x in target_plan.get('category_residuals',[])}
local_category_reservations=collections.Counter()
def active(r,category):
 _,current_missing,current_short=live();return G.cell(r) in current_missing and (category is None or current_short.get(G.group(G.cell(r)),{}).get(category,0)>0)
cases=[(x['request'],j) for x in jobs for j in range(2)]
ledger_path=out.parent/'failure_ledger.json';failure_ledger=json.loads(ledger_path.read_text()) if ledger_path.exists() else {}
def ledger_key(r):return json.dumps([*cell(r),r['_target_category'],r['_recipe_module']],separators=(',',':'))
reserved=set();skipped=[]
code=out/'code_snapshot';code.mkdir(exist_ok=True)
for name in ['protected_padding_v25_Dec13.py','existing_map_padding_v25_Dec13.py','constructive_controlled_detail_v24_Dec13.py','constructive_frontload_v25_Dec13.py','constructive_ranked_boundary_v23_Dec13.py','constructive_neighbor_sets_v10_Dec13.py','protected_padding_v22_Dec13.py','existing_map_padding_v22_Dec13.py','constructive_large_exit_core_v18_Dec13.py','constructive_exit_caps_v18_Dec13.py','constructive_all_two_v19_Dec13.py','constructive_answer_three_v20_Dec13.py','constructive_two_hub_v12_Dec13.py','constructive_bridge_v13_Dec13.py','constructive_live_portfolio_v14_Dec13.py','existing_map_padding_v11_Dec13.py','protected_padding_v11_Dec13.py','plan_live_targets_v21_Dec13.py','clear_label_placement_v5_Dec13.py',Path(__file__).name]:shutil.copy2(root/name,code/name)
shutil.copy2(main/'exploration_profiles_v22.json',code/'exploration_profiles_v22.json')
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
   with patch.object(G.Graph,'smallDist',.04),patch.object(G.Graph,'LetterPointFace',label_point):rec=G.collect_map(state,plan,plan['specifications'],[r],n,r['global_tier'],2640003+5*i,3402)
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
