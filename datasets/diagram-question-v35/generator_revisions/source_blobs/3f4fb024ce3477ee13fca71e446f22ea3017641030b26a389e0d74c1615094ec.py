"""Verify adaptive native partitions with the unchanged full question pipeline."""
from pathlib import Path
import sys,json,signal,os,tempfile,collections,hashlib,shutil,importlib
from unittest.mock import patch
round_index=0;root=Path(__file__).resolve().parent;main=root/'outputs/full_dataset_Dec12';out=root/('outputs/dual_gap_prototypes_v166_Dec14/round_'+str(round_index));out.mkdir(parents=True,exist_ok=True);sys.path.insert(0,str(main/'code_snapshot'));sys.path.insert(1,str(root))
import generate_full_dataset_Dec12 as G
from constructive_ranked_boundary_v8_Dec13 import make_map as ranked
from constructive_live_portfolio_v14_Dec13 import make_map as extension
from clear_label_placement_v5_Dec13 import label_point
from preflight_candidates_Dec13 import filter_state
G.ROOT=root;G.OUT=out
approved_modules={'constructive_native_free_coarsen_v137_Dec14','constructive_native_free_growth_v165_Dec14'}
def directed(seed,n,tier,r,index):
 module=r['_recipe_module']
 if module not in approved_modules:raise ValueError('Uncertified constructor')
 return importlib.import_module(module).make_map(seed,n,tier,r,variant=(index//5)%6),'certified_focus_'+module
G.directed=directed
import candidate_subset_sampling_Dec04 as subset_sampling
original_stream=G.stream

def hinted_stream(V,specs,need):
 origins=getattr(V.m,'source_face_origins',{});inputs=getattr(V.m,'source_inputs',{});hints=[]
 for key in ('regions','candidate_regions','source_regions'):
  labels=inputs.get(key,[])
  if labels and all(z in origins for z in labels):hints.append(tuple(origins[z] for z in labels))
 fallback=subset_sampling.choose
 def guided(seq,n,limit,rng):
  if len(seq)==len(V.fs) and all(hasattr(x,'bounded') for x in seq) and set(seq)==set(V.fs):
   selected=[h for h in hints if len(h)==n]
   if selected:return selected+list(fallback(seq,n,max(0,limit-len(selected)),rng))
  return fallback(seq,n,limit,rng)
 with patch.object(subset_sampling,'choose',guided):yield from original_stream(V,specs,need)
G.stream=hinted_stream
for name in ['graphs','images']:(out/name).mkdir(exist_ok=True)
plan=json.loads((main/'plan.json').read_text());accepted=root/'outputs/expanded_seeded_selection_Dec14';report=json.loads((accepted/'batch_report.json').read_text());proofs=json.loads((main/'availability_proofs_Dec13.json').read_text());quota={tuple(x['group']):x['answer_shortfalls'] for x in report['distributions']};contexts=collections.defaultdict(list)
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
latest,missing,short=live()
pending_items=json.loads((root/'outputs/midpoint_review_v106_Dec14/validated_candidates.json').read_text())['items'];pending_cells={G.cell(x) for x in pending_items}
selected=[]
import math
items=json.loads((accepted/'dataset.json').read_text())['items']
bycell={G.cell(x):x for x in items}
for entry in report['missing']:
 r=entry['request'];k=G.cell(r);other=k[:-1]+('simple' if k[-1]=='complex' else 'complex',)
 x=bycell.get(other)
 if x is not None or entry['reason']=='infeasible_under_retained_filters':continue
 group=next(d for d in report['distributions'] if tuple(d['group'])==G.group(k))
 categories=list(group['answer_shortfalls']) if group['answer_targets'] else [None]
 for category in categories:
  selected.append(dict(r,_target_category=category))
adjacent=[]
for r in selected:
 matches=[y for y in items if y['condition_id']==r['condition_id'] and y['property_level']==r['property_level'] and y['feature_level']==r['feature_level'] and y['global_tier']==r['global_tier'] and 1<=abs(y['region_count']-r['region_count'])<=3]
 matches.sort(key=lambda y:(y['answer_quota_category']!=r['_target_category'],abs(y['region_count']-r['region_count'])))
 for y in matches[:3]:
  module='constructive_native_free_growth_v165_Dec14' if y['region_count']<r['region_count'] else 'constructive_native_free_coarsen_v137_Dec14'
  adjacent.append(dict(r,_source_graph=str(accepted/y['graph_path']),_source_inputs=y['question_inputs'],_source_evidence=y['evidence'],_source_item_id=y['item_id'],_recipe_module=module))
# Alternate types and tiers so the bounded search tests multiple constructions early.
lanes=collections.defaultdict(list)
for r in adjacent:lanes[r['condition_id'],r['global_tier']].append(r)
cases=[(lane[i],0) for i in range(max(map(len,lanes.values()),default=0)) for lane in lanes.values() if i<len(lane)]
G.dump(out/'target_plan.json',[dict(setting=list(G.cell(r)),answer_category=r['_target_category'],source=r['_source_item_id']) for r,j in cases])
remaining_demand={(tuple(d['group']),c):v for d in report['distributions'] for c,v in d['answer_shortfalls'].items()};local_category_reservations=collections.Counter()
from quota_augmentation_targets_v116_Dec14 import active
reserved=set();skipped=[]
code=out/'code_snapshot';code.mkdir(exist_ok=True)
for name in ['quota_augmentation_targets_v116_Dec14.py','constructive_varied_junction_Dec04.py','constructive_shared_neighbors_v112_Dec14.py','constructive_equal_sets_v43_Dec14.py','constructive_midpoint_core_v106_Dec14.py','constructive_native_retessellate_v107_Dec14.py','existing_map_padding_v103_Dec14.py','protected_padding_v103_Dec14.py','constructive_native_retessellate_v95_Dec14.py','certify_native_task_proposal_v95_Dec14.py','constructive_native_free_coarsen_v137_Dec14.py','constructive_native_free_growth_v165_Dec14.py','existing_map_padding_v165_Dec14.py','task_guided_padding_v165_Dec14.py','physical_geometry_signature_Dec14.py','native_collinear_cleanup_v73_Dec14.py','constructive_native_retessellate_v73_Dec14.py','constructive_native_straighten_v63_Dec14.py','constructive_native_reroute_v61_Dec14.py','load_native_graph_Dec04.py','plan_reroute_prototypes_v60_Dec14.py','protected_padding_v36_Dec14.py','existing_map_padding_v36_Dec14.py','protected_padding_v25_Dec13.py','existing_map_padding_v25_Dec13.py','constructive_controlled_detail_v24_Dec13.py','constructive_witness_v36_Dec14.py','constructive_ranked_boundary_v23_Dec13.py','constructive_neighbor_sets_v10_Dec13.py','protected_padding_v22_Dec13.py','existing_map_padding_v22_Dec13.py','constructive_large_exit_core_v18_Dec13.py','constructive_exit_caps_v18_Dec13.py','constructive_all_two_v19_Dec13.py','constructive_answer_three_v20_Dec13.py','constructive_two_hub_v12_Dec13.py','constructive_bridge_v13_Dec13.py','constructive_live_portfolio_v14_Dec13.py','existing_map_padding_v11_Dec13.py','protected_padding_v11_Dec13.py','plan_live_targets_v21_Dec13.py','clear_label_placement_v5_Dec13.py',Path(__file__).name]:shutil.copy2(root/name,code/name)
shutil.copy2(main/'exploration_profiles_v22.json',code/'exploration_profiles_v22.json')
G.dump(code/'manifest.json',dict(source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in code.glob('*.py')},plan_sha256=plan['plan_sha256'],bounds_changed=False,filters_changed=False))
with tempfile.TemporaryDirectory(prefix='adaptive-v6-') as tmp:
 old=os.getcwd();os.chdir(tmp)
 try:
  for i,(r,j) in enumerate(cases):
   n=r['region_count']
   token=(cell(r),r['_target_category'])
   if token in reserved or local_category_reservations[G.group(cell(r)),r['_target_category']]>=remaining_demand.get((G.group(cell(r)),r['_target_category']),999):
    skipped.append(dict(setting=list(cell(r)),category=r['_target_category'],reason='already_reserved_or_no_longer_missing'));continue
   before=len(state['items'])
   with patch.object(G.Graph,'smallDist',.04),patch.object(G.Graph,'LetterPointFace',label_point):rec=G.collect_map(state,plan,plan['specifications'],[r],n,r['global_tier'],16670003+5*i,3442)
   rec['target_setting']=r
   for x in state['items'][before:]:
    if cell(x)==cell(r) and (r['_target_category'] is None or x['answer_quota_category']==r['_target_category']):
     if token not in reserved:local_category_reservations[G.group(cell(r)),r['_target_category']]+=1
     reserved.add(token)
    x['source_provenance']['constructor']=r['_recipe_module']+'.make_map'
   G.dump(out/'live_skips.json',skipped)
   if (i+1)%8==0:G.dump(out/'trial_state.json',state);print('ADAPTIVE',i+1,'/',len(cases),'items',len(state['items']),'types',len({x['condition_id'] for x in state['items']}),'errors',dict(collections.Counter(x.get('error','valid') for x in state['attempts'])),flush=True)
 finally:os.chdir(old)
G.dump(out/'preflight.json',filter_state(state,out));G.dump(out/'trial_state.json',state);print('DONE',len(cases),len(state['items']),flush=True)
