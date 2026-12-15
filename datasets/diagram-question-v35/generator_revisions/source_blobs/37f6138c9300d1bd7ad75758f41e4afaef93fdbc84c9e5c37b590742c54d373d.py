"""Verify adaptive native partitions with the unchanged full question pipeline."""
from pathlib import Path
import sys,json,signal,os,tempfile,collections,hashlib,shutil,importlib
from unittest.mock import patch
round_index=int(os.environ.get("LIVE_ROUND","0"));root=Path(__file__).resolve().parent;main=root/'outputs/full_dataset_Dec12';out=root/('outputs/witness_bulk_v41_Dec14/round_'+str(round_index));out.mkdir(parents=True,exist_ok=True);sys.path.insert(0,str(main/'code_snapshot'));sys.path.insert(1,str(root))
import generate_full_dataset_Dec12 as G
from constructive_ranked_boundary_v8_Dec13 import make_map as ranked
from constructive_live_portfolio_v14_Dec13 import make_map as extension
from clear_label_placement_v5_Dec13 import label_point
from preflight_candidates_Dec13 import filter_state
G.ROOT=root;G.OUT=out
approved_modules={'constructive_witness_v36_Dec14'}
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
from plan_live_targets_v34_Dec13 import live
latest,missing,short=live();profiles=json.loads((main/'witness_certified_profiles_v36.json').read_text());jobs=[]
completed={cell(r) for r in profiles}
for path in ['outputs/witness_review_v36_Dec14/validated_candidates.json','outputs/witness_expansion_review_v39_Dec14/validated_candidates.json']:
 completed.update(cell(x) for x in json.loads((root/path).read_text())['items'])
ledger_path=out.parent/'failure_ledger.json';failure_ledger=json.loads(ledger_path.read_text()) if ledger_path.exists() else {}
def ledger_key(r):return json.dumps([*cell(r),r['_target_category'],r['_recipe_module'],r['_witness_base_module']],separators=(',',':'))
for path in out.parent.glob('round_*/validated_candidates.json'):
 completed.update(cell(x) for x in json.loads(path.read_text())['items'])
for m in latest['missing']:
 r=m['request']
 if cell(r) in completed:continue
 for q in profiles:
  if all(r[k]==q[k] for k in ['condition_id','property_level','feature_level','global_tier']):
   minimum=int(r['property_level'])+7 if r['condition_id'] in {'C-009','C-100'} else int(r['property_level'])+int(r['feature_level'])+1
   if r['region_count']<minimum:continue
   category=q['_target_category']
   if category is not None and short.get(G.group(cell(r)),{}).get(category,0)<=0:continue
   target=dict(r,**{k:v for k,v in q.items() if k.startswith('_')});jobs.append(dict(request=target));break
cases=[(x['request'],j) for x in jobs for j in range(3)]
remaining_demand={};local_category_reservations=collections.Counter()
def active(r,category):
 _,missing_now,short_now=live();return G.cell(r) in missing_now and (category is None or short_now.get(G.group(G.cell(r)),{}).get(category,0)>0)
reserved=set();skipped=[]
code=out/'code_snapshot';code.mkdir(exist_ok=True)
for name in ['constructive_point_ring_core_v33_Dec13.py','constructive_point_ring_v33_Dec13.py','protected_padding_v36_Dec14.py','existing_map_padding_v36_Dec14.py','protected_padding_v25_Dec13.py','existing_map_padding_v25_Dec13.py','constructive_controlled_detail_v24_Dec13.py','constructive_witness_v36_Dec14.py','constructive_ranked_boundary_v23_Dec13.py','constructive_neighbor_sets_v10_Dec13.py','protected_padding_v22_Dec13.py','existing_map_padding_v22_Dec13.py','constructive_large_exit_core_v18_Dec13.py','constructive_exit_caps_v18_Dec13.py','constructive_all_two_v19_Dec13.py','constructive_answer_three_v20_Dec13.py','constructive_two_hub_v12_Dec13.py','constructive_bridge_v13_Dec13.py','constructive_live_portfolio_v14_Dec13.py','existing_map_padding_v11_Dec13.py','protected_padding_v11_Dec13.py','plan_live_targets_v21_Dec13.py','clear_label_placement_v5_Dec13.py',Path(__file__).name]:shutil.copy2(root/name,code/name)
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
   with patch.object(G.Graph,'smallDist',.04),patch.object(G.Graph,'LetterPointFace',label_point):rec=G.collect_map(state,plan,plan['specifications'],[r],n,r['global_tier'],4140003+round_index*10000+5*i,3414)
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
