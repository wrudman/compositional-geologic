"""Full factorial collection and accepted-only selection under the confirmed pilot rule.
Separate output, deterministic seeds, checkpoints, cross-N answer quotas, pair gaps.
"""
from probe_upper_feasibility_Dec04 import *
from generate_balanced_dataset_Dec04 import expand_requests
from full_batch_selection_Dec12 import select as select_final,cell,group,tok
from final_batch_selection_Dec04 import definition,apportion
from constructive_safe_oblique_Dec11 import make_map as oblique
from trial_native_transactions_Dec11 import transactions
from datetime import datetime,timezone
import shutil,platform,ast
import numpy as np
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs/full_dataset_Dec12'
SEED=202612120

def utc():return datetime.now(timezone.utc).isoformat()
def configuration():return dict(dataset_version='Dec12_2p5N_v1',seed=SEED,region_counts=list(range(5,21)),examples_per_setting=1,global_tiers=['simple','complex'],global_policy=dict(status='confirmed',confirmed_by='William, user relayed Dec12',complex_target='2.5*N',absolute_tolerance=1,paired_minimum_gap='ceil(0.75*N)',bend_requirement=None,simple='minimum internal vertices found per exact setting, subject to final answer quotas and unique geometry'),generation_controls=dict(minimum_region_area=.008,native_small_distance=.04,native_small_angle=.3,path_clearance=.06,label_min_font_size=32),quota_grouping='type + local variables + global tier, across N',layout_policy='Independent oblique recursive proposals mixed with native topology and task-directed constructions; report grid/strip/template concentrations.',seconds_per_map=6,pool_target_per_cell=6)

def specs_and_plan():
 specs=read_specs();config=configuration();requests=expand_requests(config,specs)
 infeasible={}
 for r in requests:
  k=(r['condition_id'],r['property_level'],r['feature_level'],r['region_count'],r['global_tier'])
  if k[0]=='C-055' and k[3]<int(k[1])+2:infeasible[tok(k)]='Target + ranked touching neighbors + retained non-neighbor distractor require at least '+str(int(k[1])+2)+' regions.'
 return specs,config,requests,infeasible

def eligibility(n,iv,tier):
 if tier=='complex':return abs(iv-2.5*n)<=1
 return iv<=math.floor(2.5*n+1)-math.ceil(.75*n)

def graph_of(m):
 return dict(bounds=[1,1],coordinate_system='origin_bottom_left',vertices=[dict(id=v.num,x=float(v.p.x),y=float(v.p.y)) for v in m.vertices],regions=[dict(label=f.letter,vertex_ids=[v.num for v in boundary(f)],corner_vertex_ids=[v.num for v in list(dict.fromkeys(f.trueVertices))],color_index=int(f.color)) for f in m.faces if f.bounded],generation_trace=m.generation_trace)

def macro(graph,mode):
 if 'contact' in mode:return 'protected_contacts'
 if 'parallel' in mode:return 'parallel_sources'
 pts={v['id']:(v['x'],v['y']) for v in graph['vertices']};seen=set();axis=0.;total=0.;thin=0
 for r in graph['regions']:
  ps=[pts[i] for i in r['vertex_ids']];w=max(p[0] for p in ps)-min(p[0] for p in ps);h=max(p[1] for p in ps)-min(p[1] for p in ps);thin+=max(w,h)/max(1e-9,min(w,h))>=3
  for a,b in zip(r['vertex_ids'],r['vertex_ids'][1:]+r['vertex_ids'][:1]):
   key=tuple(sorted((a,b)))
   if key in seen:continue
   seen.add(key);p,q=pts[a],pts[b]
   if any(abs(p[k]-v)<1e-8 and abs(q[k]-v)<1e-8 for k in [0,1] for v in [0,1]):continue
   length=math.dist(p,q);theta=abs(math.atan2(q[1]-p[1],q[0]-p[0]))%(math.pi/2);total+=length
   if min(theta,math.pi/2-theta)<math.radians(12):axis+=length
 if thin>=.5*len(graph['regions']):return 'strip_like'
 return 'axis_dominant' if axis/max(total,1e-9)>.70 else 'oblique_irregular'

def provenance_files():
 names=sorted(p.name for p in ROOT.glob('*.py'))+['local_review_decisions_Dec03.json','geo_bench_question_taxonomy_final (Nov 26th).xlsx']
 return {n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in names}

def init():
 OUT.mkdir(exist_ok=True)
 for name in ['graphs','images']:(OUT/name).mkdir(exist_ok=True)
 specs,config,requests,infeasible=specs_and_plan();plan=dict(schema_version='geologic.dataset.v1',config=config,requests=requests,specifications=specs,infeasible=infeasible,requested_items=len(requests),expected_feasible_items=len(requests)-len(infeasible),code_sha256=provenance_files(),python_version=platform.python_version(),created_at=utc())
 stable={k:v for k,v in plan.items() if k!='created_at'};plan['plan_sha256']=hashlib.sha256(json.dumps(stable,sort_keys=True).encode()).hexdigest()
 p=OUT/'plan.json'
 if p.exists():
  previous=json.loads(p.read_text())
  # Unrelated new scripts do not invalidate an existing batch; used source changes do.
  if previous['config']!=config or previous['specifications']!=specs:raise ValueError('Resume config/specification mismatch; use a new version directory.')
  for name,digest in previous['code_sha256'].items():
   if name in {'generate_full_dataset_Dec12.py','full_batch_selection_Dec12.py','constructive_safe_oblique_Dec11.py','trial_native_transactions_Dec11.py','generate_all_simple_review_Nov26.py','review_spec_overrides.py','local_review_decisions_Dec03.json'} and (ROOT/name).exists() and hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:raise ValueError('Resume source mismatch: '+name)
  plan=previous
 else:dump(p,plan)
 statepath=OUT/'candidate_pool.json'
 state=json.loads(statepath.read_text()) if statepath.exists() else dict(plan_sha256=plan['plan_sha256'],items=[],attempts=[],contexts={},source_imported=False,created_at=utc())
 if state['plan_sha256']!=plan['plan_sha256']:raise ValueError('Checkpoint plan mismatch')
 journal=OUT/'candidate_events.jsonl'
 if journal.exists():
  with journal.open('rb') as handle:
   handle.seek(state.get('journal_offset',0))
   while True:
    line=handle.readline()
    if not line:break
    try:event=json.loads(line)
    except json.JSONDecodeError:break
    state['items'].extend(event['new_items']);state['attempts'].append(event['attempt']);state['contexts'][event['context_key']]=event['next_index'];state['journal_offset']=handle.tell()
 return specs,config,requests,infeasible,plan,state

def checkpoint(state,plan,phase,save_pool=True):
 state['updated_at']=utc()
 if save_pool:dump(OUT/'candidate_pool.json',state)
 counts=collections.Counter((x['region_count'],x['global_tier']) for x in state['items'])
 dump(OUT/'progress.json',dict(phase=phase,updated_at=utc(),requested_items=plan['requested_items'],candidate_items=len(state['items']),unique_candidate_geometries=len({x['diagram_signature'] for x in state['items']}),attempted_maps=len(state['attempts']),contexts=state['contexts'],candidate_counts={str(k):v for k,v in counts.items()},release_ready=False))

def store_assets(graph,image_path):
 encoded=json.dumps(graph,sort_keys=True,default=lambda x:float(x) if hasattr(x,'item') else str(x));asset=hashlib.sha256(encoded.encode()).hexdigest()[:24];gp=f'graphs/{asset}.json';ip=f'images/{asset}.png'
 if not (OUT/gp).exists():dump(OUT/gp,graph)
 if not (OUT/ip).exists():shutil.copy2(image_path,OUT/ip)
 return gp,ip

def import_sources(state,requests):
 allowed={tuple(r[k] for k in ['condition_id','property_level','feature_level','region_count','global_tier']) for r in requests};seen=set();added=0
 sources=[('outputs/pilot_ratio25_Dec11','state.json'),('outputs/five_region_HK_dataset_Nov27','dataset.json'),('outputs/five_region_HK_dataset_Nov27','global_candidates.json')]
 for folder,filename in sources:
  src=ROOT/folder;p=src/filename
  if not p.exists():continue
  data=json.loads(p.read_text());items=data.get('items',data.get('candidates',[]))+data.get('baseline',[])
  for original in items:
   try:
    graph=json.loads((src/original['graph_path']).read_text());n=len(graph['regions']);iv=sum(all(1e-8<t<1-1e-8 for t in (v['x'],v['y'])) for v in graph['vertices'])
    tiers=['complex'] if eligibility(n,iv,'complex') else ['simple'] if eligibility(n,iv,'simple') else []
    for tier in tiers:
     k=original['condition_id'],original['property_level'],original['feature_level'],n,tier
     if k not in allowed:continue
     sig=signature(graph);ident=(k,sig,original.get('question'),original.get('answer'))
     if ident in seen:continue
     seen.add(ident);x=copy.deepcopy(original);gp,ip=store_assets(graph,src/x['diagram_path']);x.update(source_item_id=x.get('item_id'),source_provenance=dict(kind='reused_valid_candidate',source_dataset=folder,source_file=filename,original_global_tier=x.get('global_tier')),global_tier=tier,region_count=n,graph_path=gp,diagram_path=ip,layout_macro_family=macro(graph,x.get('construction_mode','cached')),render_seed=None,batch_seed=SEED)
     x=prepare(x,OUT,graph);x['item_id']='candidate_'+hashlib.sha256(repr(ident).encode()).hexdigest()[:24];state['items'].append(x);added+=1
   except (ValueError,KeyError,AssertionError,IndexError) as e:state.setdefault('import_failures',[]).append(dict(source=folder,item_id=original.get('item_id'),error=str(e)))
 state['source_imported']=True;return added

def directed(seed,n,tier,r,i):
 cid,p,f=r['condition_id'],r['property_level'],r['feature_level']
 if cid=='C-092':
  from constructive_C092_split_Nov27 import make_map
  return make_map(seed,'balanced_'+tier,n,1+seed%3),'directed_line_hits'
 if cid=='C-100':
  from constructive_C100_ratio25_Dec11 import make_map
  return make_map(seed,n,int(p)),'protected_contacts'
 if cid=='C-043' and p in (3,4):
  from constructive_C043_ratio25_Dec11 import make_map
  return make_map(seed,n,tier),'parallel_sources'
 if cid in {'C-009','C-097','C-098','C-099'} and n>=10:
  from constructive_C097_twelve_Dec04 import make_map
  return make_map(seed,n,int(f or p) if int(f or p) in (2,4,6) else 4,12),'protected_point_contacts'
 import generate_crossed_N_pilot_Dec05 as old
 with transactions():return old.constructor(cid,p,f,n,seed,(2*i if tier=='simple' else 2*i+1),None)

def collect_map(state,plan,specs,reqs,n,tier,index,context_index):
 seed=SEED+context_index*1000000+index;rec=dict(region_count=n,global_tier=tier,index=index,diagram_seed=seed,started_at=utc(),added=0);start=time.monotonic()
 # Fair rotation across question types prevents late stream sections from starving.
 counts=collections.Counter(cell(x) for x in state['items']);ids=sorted({r['condition_id'] for r in reqs});rng=random.Random(seed)
 ids.sort(key=lambda cid:(min(counts[(r['condition_id'],r['property_level'],r['feature_level'],n,tier)] for r in reqs if r['condition_id']==cid),rng.random()))
 rotation=sorted(ids);offset=(index*4)%len(rotation);explore=(rotation+rotation)[offset:offset+4];chosen_ids=list(dict.fromkeys(ids[:4]+explore));pending=[r for r in reqs if r['condition_id'] in chosen_ids];r=rng.choice(pending);directed_request=copy.deepcopy(r)
 try:
  signal.alarm(plan['config']['seconds_per_map'])
  with contextlib.redirect_stdout(io.StringIO()),patch.object(DrawGraph,'DrawGraph',lambda*a:None),patch.object(Graph,'smallDist',.04),patch.object(Split,'MIN_AREA_THRESHOLD',.008):
   if index%5 in (0,1,2):
    probability=(.85 if n<=8 else .72 if n<=14 else .78) if tier=='complex' else (0. if index%3 else .20)
    m=oblique(seed,n,'complex' if probability else 'simple',path_probability=probability);mode='independent_oblique' if probability else 'independent_straight'
   elif index%5==3:
    m,mode=directed(seed,n,tier,r,index);chosen_ids=[r['condition_id']]+chosen_ids[:7];pending=[z for z in reqs if z['condition_id'] in chosen_ids]
   else:
    with transactions():m=make_map(seed,'protected' if tier=='simple' else 'global_complex',n)
    mode='native_mixed_topology'
  if not GraphCheck.GraphCheck(m.vertices,m.edges,m.faces):raise ValueError('native_graph_check')
  V=MapView(m);iv=sum(insideframe(v) for v in m.vertices);rec.update(actual_region_count=len(V.fs),internal_vertices=iv,construction_mode=mode)
  if len(V.fs)!=n:raise ValueError('requested_N_mismatch')
  if min(V.areas.values())<.008-1e-9:raise ValueError('minimum_region_area')
  if not eligibility(n,iv,tier):raise ValueError('global_vertex_eligibility')
  V.seed=seed;V.global_condition='unclassified';V.c042_preserve_lower=True
  targets={}
  if index%4:
   category_counts=collections.Counter((group(cell(x)),x['answer_quota_category']) for x in state['items'])
   for request in pending:
    k=tuple(request[z] for z in ['condition_id','property_level','feature_level','region_count','global_tier']);weights=definition(*k[:3])
    if weights:
     best=min(category_counts[group(k),c]/w for c,w in weights.items());targets[k]=rng.choice([c for c,w in weights.items() if category_counts[group(k),c]/w==best])
  apply_targets(V,pending,targets);guide_secondary_axes(V,state['items'],pending,seed);graph=graph_of(m);need=collections.defaultdict(list)
  for r in pending:need[r['condition_id']].append((r['property_level'],r['feature_level']))
  if 'C-013' in need:
   from taxonomy_geometry_20261112 import spaced_subset
   V.c013_proposals=[]
   for p,f in need['C-013']:
    for ref in V.fs:
     picked=spaced_subset([(g,math.dist(V.centers[ref],V.centers[g])) for g in V.fs if g is not ref],int(p),ratio=1.2)
     if picked:V.c013_proposals.append(([g for g,d in picked],ref))
  found={}
  try:
   for x in stream(V,specs,need):
    if not extra_controls(x,graph):continue
    x.update(global_tier=tier,region_count=n,diagram_seed=seed,interior_vertex_count=iv,construction_mode=mode,sampling_policy='Dec12 full native portfolio',generation_controls=plan['config']['generation_controls'])
    x=prepare(x,OUT,graph);identity=(cell(x),x['answer_quota_category'],x.get('rotation_quota_category'),x.get('extension_orientation_bin'))
    if identity not in found:found[identity]=x
  except TimeoutError:rec['task_stream_budget_exhausted']=True
  signal.alarm(0)
  if not found:raise ValueError('no_task_candidate_under_retained_filters')
  render_seed=(seed+918273)%2**32;np.random.seed(render_seed);random.seed(render_seed)
  with contextlib.redirect_stdout(io.StringIO()):DrawGraph.DrawGraph(m.faces,1,1)
  graph['rendering']=dict(renderer='DrawGraph.DrawGraph',render_seed=render_seed,platform=platform.system(),image_size=[1000,1000],minimum_label_font_size=32)
  gp,ip=store_assets(graph,Path('Attempt1_color.png'));saved=json.loads((OUT/gp).read_text());family=macro(saved,mode)
  for j,x in enumerate(found.values()):
   x.update(item_id=f'candidate_{seed}_{j}',batch_seed=SEED,render_seed=render_seed,graph_path=gp,diagram_path=ip,layout_macro_family=family,generated_at=utc(),source_provenance=dict(kind='new_native',constructor=mode,diagram_seed=seed,render_seed=render_seed,construction_parameters=dict(n=n,tier=tier,selected_task_request=directed_request,context_index=context_index,map_index=index)))
   state['items'].append(prepare(x,OUT,saved))
  rec['added']=len(found)
 except (ValueError,AssertionError,StopIteration,ZeroDivisionError,TimeoutError,IndexError,AttributeError,KeyError) as e:rec['error']=str(e) or type(e).__name__
 finally:signal.alarm(0)
 rec['seconds']=round(time.monotonic()-start,3);state['attempts'].append(rec)
 return rec

def finalize(state,plan,requests,infeasible):
 chosen,report=select_final(state['items'],requests,OUT,SEED,time_limit=90,infeasible=infeasible)
 chosen=copy.deepcopy(chosen)
 # Preserve canonical evidence and add explicit released-schema metadata.
 reqmap={tuple(r[k] for k in ['condition_id','property_level','feature_level','region_count','global_tier']):r for r in requests};specs=plan['specifications']
 for i,x in enumerate(chosen):
  x['source_candidate_id']=x['item_id'];x.pop('pilot_structure',None);x.pop('global_condition',None);x['item_id']=f'Dec12_{i+1:06d}';row=specs[x['condition_id']];x['combination_labels']=dict(property=row.get('C',''),feature=row.get('D',''),secondary_operation=row.get('E',''));x['batch_seed']=SEED
  axis={}
  for field in ['property_level','feature_level']:
   values=sorted({r[field] for r in requests if r['condition_id']==x['condition_id'] and r[field] is not None});v=x[field];axis[field]=None if v is None else 'lower' if v==values[0] else 'upper' if v==values[-1] else 'middle'
  x['local_complexity']=dict(property_name=row['H'],property_value=x['property_level'],property_band=axis['property_level'],feature_name=row['J'],feature_value=x['feature_level'],feature_band=axis['feature_level'],crossed=bool(pairs(row)));x['local_level']='crossed' if pairs(row) else axis['property_level'] or axis['feature_level'];x['interior_vertex_count']=x['layout_metadata']['internal_vertices']
  x['global_complexity']=dict(tier=x['global_tier'],number_of_regions=x['region_count'],internal_vertices=x['layout_metadata']['internal_vertices'],internal_vertex_ratio=x['layout_metadata']['internal_vertices']/x['region_count'],internal_bends=x['layout_metadata']['internal_bends'],bent_interfaces=x['layout_metadata']['bend_interfaces'],complex_target=2.5*x['region_count'],minimum_paired_gap=math.ceil(.75*x['region_count']))
  x['pair_id']=tok(cell(x)[:4]);x['answer_format']=answer_format(x['condition_id'],x)
  x['file_sha256']={field:hashlib.sha256((OUT/x[field]).read_bytes()).hexdigest() for field in ['graph_path','diagram_path']}
 bypair=collections.defaultdict(dict)
 for x in chosen:bypair[x['pair_id']][x['global_tier']]=x
 for pair in bypair.values():
  for x in pair.values():
   y=next((y for y in pair.values() if y is not x),None);x['paired_item_id']=y['item_id'] if y else None;x['pair_status']='complete' if y else 'unpaired'
   x['paired_internal_vertex_difference']=pair['complex']['layout_metadata']['internal_vertices']-pair['simple']['layout_metadata']['internal_vertices'] if len(pair)==2 else None
 data=dict(schema_version='geologic.dataset.v1',dataset_version=plan['config']['dataset_version'],plan_sha256=plan['plan_sha256'],batch_seed=SEED,config=plan['config'],specifications=specs,items=chosen,release_ready=False,selection_stage='accepted-only checkpoint; not final release',report_path='batch_report.json')
 dump(OUT/'dataset.json',data)
 import validate_five_region_HK_dataset_Nov27 as validator
 with patch.object(validator,'OUT',OUT),contextlib.redirect_stdout(io.StringIO()):audit=validator.run()
 # Different constructor configurations may legitimately reuse a seed. Geometry,
 # not the seed alone, is independently required to be unique.
 issues=[a for a in audit['issues'] if a!='Distinct map per example']
 if issues:
  bad={x['source_candidate_id'] for x in chosen if any(a.startswith(x['item_id']+':') for a in issues)}
  if bad:
   state.setdefault('quarantined',[]).extend(issues);state['items']=[x for x in state['items'] if x['item_id'] not in bad];checkpoint(state,plan,'quarantine_and_reselect');return finalize(state,plan,requests,infeasible)
  raise ValueError(issues)
 assert len({x['diagram_signature'] for x in chosen})==len(chosen)
 report.update(validation=dict(issues=issues,assertions=audit['assertions'],scope=audit['scope']),updated_at=utc(),plan_sha256=plan['plan_sha256'],known_infeasible=infeasible)
 warnings=[]
 for g in report['distributions']:
  total=g['accepted']
  for family,count in g['macro_layouts'].items():
   if total>=4 and family in ['axis_dominant','strip_like'] and count/total>.5:warnings.append(dict(group=g['group'],family=family,count=count,total=total))
 report['layout_warnings']=warnings;report['release_ready']=report['release_ready'] and not warnings
 for x in chosen:x['validation']=dict(status='passed',validator='validate_five_region_HK_dataset_Nov27',batch_plan_sha256=plan['plan_sha256'])
 data['items']=chosen;data['release_ready']=report['release_ready'];dump(OUT/'dataset.json',data);dump(OUT/'batch_report.json',report)
 dump(OUT/'accepted_ledger.json',[dict(item_id=x['item_id'],condition_id=x['condition_id'],setting=list(cell(x)),diagram_signature=x['diagram_signature'],answer_category=x['answer_quota_category'],pair_id=x['pair_id']) for x in chosen])
 from full_dataset_report_Dec12 import render
 render(OUT,report)
 print(json.dumps(dict(accepted=len(chosen),planned=len(requests),pairs=report['complete_pairs'],release_ready=report['release_ready'],validation_issues=len(issues))),flush=True)
 return report

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--rounds',type=int,default=4);ap.add_argument('--maps-per-context',type=int,default=100);ap.add_argument('--select-only',action='store_true');ap.add_argument('--plan-only',action='store_true');a=ap.parse_args();specs,config,requests,infeasible,plan,state=init()
 if a.plan_only:print(json.dumps(dict(planned=len(requests),feasible=len(requests)-len(infeasible),types=len(specs))));return
 def timeout(*_):raise TimeoutError('per_map_budget')
 signal.signal(signal.SIGALRM,timeout)
 if not state['source_imported']:print('Imported',import_sources(state,requests),'warm-start candidates',flush=True);checkpoint(state,plan,'warm_start')
 if a.select_only:finalize(state,plan,requests,infeasible);return
 contexts=collections.defaultdict(list)
 for r in requests:
  if tok(tuple(r[k] for k in ['condition_id','property_level','feature_level','region_count','global_tier'])) not in infeasible:contexts[r['region_count'],r['global_tier']].append(r)
 # Complete each broad pass before spending the next pass on any one N.
 order=sorted(contexts,key=lambda k:(k[0] not in [8,14,20],[8,14,20].index(k[0]) if k[0] in [8,14,20] else k[0],k[1]=='complex'))
 old=os.getcwd()
 with tempfile.TemporaryDirectory(prefix='full-native-Dec12-') as tmp:
  os.chdir(tmp)
  try:
   for round_index in range(a.rounds):
    for context_index,k in enumerate(order):
     n,tier=k;start=state['contexts'].get(tok(k),0)
     for i in range(start,start+a.maps_per_context):
      before=len(state['items']);rec=collect_map(state,plan,specs,contexts[k],n,tier,i,context_index);state['contexts'][tok(k)]=i+1
      with (OUT/'candidate_events.jsonl').open('ab') as journal:
       journal.write((json.dumps(dict(new_items=state['items'][before:],attempt=rec,context_key=tok(k),next_index=i+1),default=lambda z:float(z) if hasattr(z,'item') else str(z))+'\n').encode());state['journal_offset']=journal.tell()
      if (i+1)%10==0:checkpoint(state,plan,'collecting',save_pool=False);print('Round',round_index+1,'N',n,tier,'maps',i+1,'pool',len(state['items']),flush=True)
     checkpoint(state,plan,'context_complete',save_pool=False)
    checkpoint(state,plan,'selecting_round');report=finalize(state,plan,requests,infeasible)
    if report['release_ready']:break
   checkpoint(state,plan,'collection_passes_complete')
   if not (OUT/'dataset.json').exists():finalize(state,plan,requests,infeasible)
  finally:os.chdir(old)
if __name__=='__main__':main()
