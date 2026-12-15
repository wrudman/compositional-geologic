"""Verify adaptive native partitions with the unchanged full question pipeline."""
from pathlib import Path
import sys,json,signal,os,tempfile,collections,hashlib,shutil,importlib
from unittest.mock import patch
round_index=0;root=Path(__file__).resolve().parent;main=root/'outputs/full_dataset_Dec12';out=root/('outputs/broad_cores_prototypes_v50_Dec14/round_'+str(round_index));out.mkdir(parents=True,exist_ok=True);sys.path.insert(0,str(main/'code_snapshot'));sys.path.insert(1,str(root))
import generate_full_dataset_Dec12 as G
from constructive_ranked_boundary_v8_Dec13 import make_map as ranked
from constructive_live_portfolio_v14_Dec13 import make_map as extension
from clear_label_placement_v5_Dec13 import label_point
from preflight_candidates_Dec13 import filter_state
G.ROOT=root;G.OUT=out
approved_modules={'constructive_broad_cores_v50_Dec14'}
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
latest,missing,short=live();recipes={'C-021':'widest','C-107':'seven_lengths','C-123':'equal_edge_sets','C-113':'crossed_counts','C-074':'two_boundary_counts','C-116':'two_boundary_counts','C-063':'late_angle','C-060':'degree_chain'};groups=collections.defaultdict(list)
for m in latest['missing']:
 r=m['request'];c,p,f,n,t=cell(r)
 if c not in recipes or G.tok(cell(r)) in proofs:continue
 if c=='C-107' and p!=7 or c=='C-060' and f!=2 or c in ('C-074','C-116') and p!=24:continue
 groups[G.group(cell(r))].append(r)
selected=[]
for g,rs in groups.items():
 categories=short.get(g,{}) or {None:1}
 if g[0]=='C-123':categories={k:v for k,v in categories.items() if k=='"Yes"'}
 if not categories:continue
 ordered=sorted(rs,key=lambda r:(abs(r['region_count']-16),-r['region_count']))
 for j,r in enumerate(ordered[:2]):
  category=sorted(categories,key=lambda c:-categories[c])[j%len(categories)]
  selected.append(dict(request=dict(r,_target_category=category,_recipe_module='constructive_broad_cores_v50_Dec14',_core_recipe=recipes[g[0]])))
cases=[(x['request'],j) for x in selected for j in range(3)]
remaining_demand={};local_category_reservations=collections.Counter()
def active(r,category):
 _,missing_now,short_now=live();return G.cell(r) in missing_now and (category is None or short_now.get(G.group(G.cell(r)),{}).get(category,0)>0)
reserved=set();skipped=[]
code=out/'code_snapshot';code.mkdir(exist_ok=True)
for name in ['constructive_broad_cores_v50_Dec14.py','protected_padding_v49_Dec14.py','existing_map_padding_v49_Dec14.py','constructive_C107_strict_v49_Dec14.py','constructive_pilot_widest_Dec04.py','constructive_C113_twenty_Dec04.py','constructive_C113_reserved_background_Dec03.py','constructive_upper_counts_Dec04.py','constructive_C063_late_found_Dec04.py','constructive_degree_chain_Dec13.py','protected_padding_v36_Dec14.py','existing_map_padding_v36_Dec14.py','protected_padding_v25_Dec13.py','existing_map_padding_v25_Dec13.py','constructive_controlled_detail_v24_Dec13.py','constructive_witness_v36_Dec14.py','constructive_ranked_boundary_v23_Dec13.py','constructive_neighbor_sets_v10_Dec13.py','protected_padding_v22_Dec13.py','existing_map_padding_v22_Dec13.py','constructive_large_exit_core_v18_Dec13.py','constructive_exit_caps_v18_Dec13.py','constructive_all_two_v19_Dec13.py','constructive_answer_three_v20_Dec13.py','constructive_two_hub_v12_Dec13.py','constructive_bridge_v13_Dec13.py','constructive_live_portfolio_v14_Dec13.py','existing_map_padding_v11_Dec13.py','protected_padding_v11_Dec13.py','plan_live_targets_v21_Dec13.py','clear_label_placement_v5_Dec13.py',Path(__file__).name]:shutil.copy2(root/name,code/name)
shutil.copy2(main/'exploration_profiles_v22.json',code/'exploration_profiles_v22.json')
G.dump(code/'manifest.json',dict(source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in code.glob('*.py')},plan_sha256=plan['plan_sha256'],bounds_changed=False,filters_changed=False))
with tempfile.TemporaryDirectory(prefix='adaptive-v6-') as tmp:
 old=os.getcwd();os.chdir(tmp)
 try:
  for i,(r,j) in enumerate(cases):
   n=r['region_count']
   token=(cell(r),r['_target_category'])
   if token in reserved or local_category_reservations[G.group(cell(r)),r['_target_category']]>=remaining_demand.get((G.group(cell(r)),r['_target_category']),999) or not active(r,r['_target_category']):
    skipped.append(dict(setting=list(cell(r)),category=r['_target_category'],reason='already_reserved_or_no_longer_missing'));continue
   before=len(state['items'])
   with patch.object(G.Graph,'smallDist',.04),patch.object(G.Graph,'LetterPointFace',label_point):rec=G.collect_map(state,plan,plan['specifications'],[r],n,r['global_tier'],5040003+5*i,3422)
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
