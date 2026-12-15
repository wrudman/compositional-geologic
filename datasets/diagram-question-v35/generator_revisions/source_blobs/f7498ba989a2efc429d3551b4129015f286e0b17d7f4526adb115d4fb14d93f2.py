"""Verify adaptive native partitions with the unchanged full question pipeline."""
from pathlib import Path
import sys,json,signal,os,tempfile,collections,hashlib,shutil,importlib
from unittest.mock import patch
round_index=0;root=Path(__file__).resolve().parent;main=root/'outputs/full_dataset_Dec12';out=root/('outputs/single_partner_growth_v245_Dec14/round_'+str(round_index));out.mkdir(parents=True,exist_ok=True);sys.path.insert(0,str(main/'code_snapshot'));sys.path.insert(1,str(root))
import generate_full_dataset_Dec12 as G
from constructive_ranked_boundary_v8_Dec13 import make_map as ranked
from constructive_live_portfolio_v14_Dec13 import make_map as extension
from clear_label_placement_v5_Dec13 import label_point
from preflight_candidates_Dec13 import filter_state
G.ROOT=root;G.OUT=out
approved_modules={'constructive_contact_step_budget_v175_Dec14','constructive_crossed_contact_coarsen_Dec14','constructive_native_free_growth_v202_Dec14'}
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
  if inputs.get('edges') and seq and isinstance(seq[0],tuple) and len(seq[0])==3 and isinstance(seq[0][1],dict):
   pool={frozenset((edge['a'].num,edge['b'].num)):entry for entry in seq for edge in [entry[1]]}
   keys=[frozenset(pair) for pair in inputs['edges']]
   if len(keys)==n and all(key in pool for key in keys):
    return [tuple(pool[key] for key in keys)]+list(fallback(seq,n,limit,rng))
  if len(seq)==len(V.fs) and all(hasattr(x,'bounded') for x in seq) and set(seq)==set(V.fs):
   selected=[h for h in hints if len(h)==n]
   if selected:return selected+list(fallback(seq,n,max(0,limit-len(selected)),rng))
  return fallback(seq,n,limit,rng)
 with patch.object(subset_sampling,'choose',guided):yield from original_stream(V,specs,need)
G.stream=hinted_stream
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
latest,missing,short=live()
pending_items=json.loads((root/'outputs/midpoint_review_v106_Dec14/validated_candidates.json').read_text())['items'];pending_cells={G.cell(x) for x in pending_items}
checkpoint=root/'outputs/union_crossed_selection_Dec14'
accepted=json.loads((checkpoint/'dataset.json').read_text())['items']
official=json.loads((checkpoint/'batch_report.json').read_text())
shortfalls={tuple(row['group']):row['answer_shortfalls'] for row in official['distributions']}
occupied={G.cell(x) for x in accepted}
selected=[]
by_cell={G.cell(x):x for x in accepted}
for partner in accepted:
 k=G.cell(partner);n=k[3];tier='simple' if k[4]=='complex' else 'complex'
 opposite=k[:4]+(tier,)
 if k[0]!='C-036' or tier!='simple':continue
 if opposite in occupied or G.tok(opposite) in official['known_infeasible']:continue
 categories=shortfalls.get(G.group(opposite),{})
 for delta in range(1,8):
  source=by_cell.get(k[:3]+(n-delta,tier))
  if source is None:continue
  iv=partner['interior_vertex_count'];gap=(3*n+3)//4
  cats=[c for c,v in categories.items() if v>0]
  cats.sort(key=lambda c:c!=source['answer_quota_category'])
  selected.append(dict(condition_id=k[0],property_level=k[1],feature_level=k[2],region_count=n,global_tier=tier,count=1,_target_category=cats[0] if cats else None,_source_graph=str(checkpoint/source['graph_path']),_source_inputs=source['question_inputs'],_source_evidence=source['evidence'],_source_item_id=source['item_id'],_recipe_module='constructive_native_free_growth_v202_Dec14',_simple_max_iv=iv-gap,_complex_min_iv=iv+gap))
cases=[]
for batch in (233,234,235,237,242):
 for source in json.loads((root/f'outputs/single_partner_review_v{batch}_Dec14/validated_candidates.json').read_text())['items']:
  for entry in official['missing']:
   r=entry['request'];n=r['region_count'];delta=n-source['region_count'];tier=r['global_tier']
   if not delta or delta < -3 or delta>5 or G.cell(r)[:3]!=G.cell(source)[:3] or source['global_tier']!=tier:continue
   partner=by_cell.get(G.cell(r)[:4]+('complex' if tier=='simple' else 'simple',))
   gap=(3*n+3)//4
   upper=(partner['interior_vertex_count'] if partner and tier=='simple' else int(2.5*n+1))-gap
   lower=(partner['interior_vertex_count']+gap if partner and tier=='complex' else 0)
   request=dict(r,_target_category='"all"',_simple_max_iv=upper,_complex_min_iv=lower,_recipe_module='constructive_crossed_contact_coarsen_Dec14' if delta<0 else 'constructive_native_free_growth_v202_Dec14',_source_graph=source['graph_path'],_source_inputs=source['question_inputs'],_source_evidence=source['evidence'],_source_item_id=source['item_id'])
   cases.extend((request,j) for j in range(3))
remaining_demand={};local_category_reservations=collections.Counter()
from quota_augmentation_targets_v116_Dec14 import active
reserved=set();skipped=[]
code=out/'code_snapshot';code.mkdir(exist_ok=True)
for name in ['constructive_contact_step_budget_v175_Dec14.py','quota_augmentation_targets_v116_Dec14.py','constructive_varied_junction_Dec04.py','constructive_shared_neighbors_v112_Dec14.py','constructive_equal_sets_v43_Dec14.py','constructive_midpoint_core_v106_Dec14.py','constructive_contact_step_budget_v175_Dec14.py','existing_map_padding_v103_Dec14.py','protected_padding_v103_Dec14.py','constructive_native_retessellate_v95_Dec14.py','certify_native_task_proposal_v95_Dec14.py','constructive_native_free_growth_v202_Dec14.py','constructive_crossed_contact_coarsen_Dec14.py','task_guided_padding_v202_Dec14.py','existing_map_padding_v202_Dec14.py','physical_geometry_signature_Dec14.py','native_collinear_cleanup_v73_Dec14.py','constructive_native_retessellate_v73_Dec14.py','constructive_native_straighten_v63_Dec14.py','constructive_native_reroute_v61_Dec14.py','load_native_graph_Dec04.py','plan_reroute_prototypes_v60_Dec14.py','protected_padding_v36_Dec14.py','existing_map_padding_v36_Dec14.py','protected_padding_v25_Dec13.py','existing_map_padding_v25_Dec13.py','constructive_controlled_detail_v24_Dec13.py','constructive_witness_v36_Dec14.py','constructive_ranked_boundary_v23_Dec13.py','constructive_neighbor_sets_v10_Dec13.py','protected_padding_v22_Dec13.py','existing_map_padding_v22_Dec13.py','constructive_large_exit_core_v18_Dec13.py','constructive_exit_caps_v18_Dec13.py','constructive_all_two_v19_Dec13.py','constructive_answer_three_v20_Dec13.py','constructive_two_hub_v12_Dec13.py','constructive_bridge_v13_Dec13.py','constructive_live_portfolio_v14_Dec13.py','existing_map_padding_v11_Dec13.py','protected_padding_v11_Dec13.py','plan_live_targets_v21_Dec13.py','clear_label_placement_v5_Dec13.py',Path(__file__).name]:shutil.copy2(root/name,code/name)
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
   with patch.object(G.Graph,'smallDist',.04),patch.object(G.Graph,'LetterPointFace',label_point):rec=G.collect_map(state,plan,plan['specifications'],[r],n,r['global_tier'],24590003+5*i,3442)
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
