"""Isolated upper/crossed-condition tests; explicitly no global classification."""
import argparse,collections,contextlib,copy,hashlib,html,io,json,math,os,random,signal,tempfile,time
from pathlib import Path
from unittest.mock import patch
import DrawGraph,Graph,GraphCheck,Split
from generate_five_region_HK_dataset_Nov27 import OUT as DATA,make_map,dump,levels,answer_format
from generate_all_simple_review_Nov26 import read_specs,stream,boundary,insideframe,key
from taxonomy_geometry_20261112 import MapView
from cross_local_levels_Dec04 import pairs
from reference_label_numbering import internal
from participant_wording_Dec03 import format_question
from display_variable_labels import format_variables
from final_batch_selection_Dec04 import definition,apportion,primary,prepare,select,write_report_html
from batch_candidate_guidance_Dec04 import apply_targets,guide_secondary_axes
from generate_balanced_dataset_Dec04 import extra_controls
from unique_diagram_policy_Dec03 import signature
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'outputs/upper_feasibility_Dec04';SEED=612040000

def build_cases(specs):
 cases={}
 for cid,r in specs.items():
  ps,fs=levels(r['I']),levels(r['K']);cases[cid,ps[-1],fs[-1]]='upper'
  for p,f in pairs(r) or []:cases[cid,p,f]='crossed'
 return cases

def sample_count(cid,p,f):
 weights=definition(cid,p,f)
 return 10 if cid in {'C-039','C-063','C-066','C-101','C-105'} else max(2,len(weights))

def constructor(cid,p,f,seed,i,target):
 rng=random.Random(seed);n=[12,16,20][(i//4)%3]
 if cid in {'C-057','C-120'} and f==2 and p in (4,7) and i%3==0:
  from constructive_feasibility_bands_Dec04 import two_neighbor_line
  return two_neighbor_line(seed,p),'directed_two_neighbor_concavity'
 if cid in {'C-013','C-042','C-049','C-050'} and i%3==0:
  from constructive_feasibility_bands_Dec04 import make_map as build
  mode={'C-013':'centroid','C-042':'centroid_ray','C-049':'vertex_ray','C-050':'line'}[cid]
  return build(seed,mode,json.loads(target) if target is not None else None,n),'directed_graded_bands'
 if cid in {'C-057','C-120'} and f==2 and i%3==0:
  from constructive_feasibility_bands_Dec04 import two_neighbor_line
  return two_neighbor_line(seed,p),'directed_two_neighbor_concavity'
 if cid in {'C-072','C-074','C-113','C-114','C-116','C-035','C-063','C-105','C-106','C-021'} and i%3==0:
  from constructive_upper_counts_Dec04 import make_map as build
  return build(seed,2 if cid in {'C-074','C-116','C-021'} else 3,26 if cid in {'C-063','C-105'} else 24,8,asymmetric=cid in {'C-074','C-116'} and target is not None and json.loads(target)=='No'),'directed_boundary_workload'
 if cid in {'C-073','C-115','C-101','C-122','C-108'} and i%3==0:
  from constructive_C059_cross_Dec04 import make_map as build
  return build(seed,2,12,'complex' if i%2 else 'simple',n),'directed_union_boundary'
 if cid in {'C-102','C-123'} and i%3==0:
  if cid=='C-102' and target is not None and json.loads(target)=='No':
   from constructive_varied_junction_Dec04 import star_contacts
   return star_contacts(seed,10,True),'directed_tenway_contacts'
  from constructive_shared_neighbors_six_Dec04 import build
  return build(seed,cid=='C-102',3,shared_count=6,mismatch=(cid=='C-123' and target is not None and json.loads(target)=='No')),'directed_six_shared_neighbors'
 if cid=='C-002':return make_map(seed,'straight' if i%2==0 else 'global_complex_early',int(p)),'native_count'
 if cid=='C-059' and i%3!=2:
  from constructive_C059_cross_Dec04 import make_map as build
  return build(seed,p,f,'complex' if i%2 else 'simple',n),'directed_union'
 if cid=='C-038' and p==6 and i%4==0:
  from constructive_C038_internal_Dec04 import make_map as build
  return build(seed,json.loads(target) if target is not None else rng.choice(['Yes','No'])),'directed_edge_chain'
 if (cid in {'C-118','C-121'} or cid=='C-120' and f==6) and i%3==0:
  from constructive_C121_six_Dec04 import make_map as build
  return build(seed,'complex' if i%2 else 'simple',n,geometry_seed=532000064 if i%2==0 else 532010092),'directed_shared_edges'
 if cid in {'C-009','C-097','C-098','C-099','C-100','C-012','C-111','C-035','C-070','C-112','C-021','C-063','C-105'} and i%4==0:
  if cid=='C-100':
   from constructive_C100_six_Dec04 import make_map as build
   return build(seed,n,'complex' if i%2 else 'simple',6),'directed_contact_heights'
  if cid=='C-099':
   from constructive_C099_seven_Dec04 import make_map as build
   return build(seed,max(18,n)),'directed_seven_contacts'
  from constructive_C097_twelve_Dec04 import make_map as build
  return build(seed,n,6 if i%8==0 else 4,12),'directed_point_contacts'
 if cid in {'C-006','C-079','C-080','C-081'} and i%3==0:
  from constructive_varied_junction_Dec04 import star_contacts
  return star_contacts(seed,8,True),'directed_incident_junction'
 if cid=='C-092' and i%3==0:
  from constructive_C092_split_Nov27 import make_map as build
  return build(seed,'global_complex_early',n,1+seed%3),'directed_line_hits'
 if cid=='C-107' and i%3==0:
  from constructive_C107_seven_Dec03 import make_map as build
  return build(seed,n),'directed_seven_sides'
 if cid in {'C-102','C-123'} and i%3==0:
  from constructive_equal_neighbor_sets_Dec03 import build
  return build(seed,cid=='C-102',3),'directed_equal_neighbor_sets'
 if cid in {'C-057','C-120'} and p==2 and f==2 and i%3==0:
  from constructive_C057_direct_Dec03 import make_map as build
  return build(seed),'directed_two_neighbor_line'
 mode=['straight','global_complex_early','one_bend','three_bends','global_complex','protected'][i%6]
 return make_map(seed,mode,n),mode

def initialize(specs,cases):
 OUT.mkdir(exist_ok=True);(OUT/'graphs').mkdir(exist_ok=True);(OUT/'images').mkdir(exist_ok=True)
 if (OUT/'state.json').exists():return json.loads((OUT/'state.json').read_text())
 docs=[json.loads((DATA/n).read_text()) for n in ['dataset.json','global_candidates.json']];candidates=[]
 for doc in docs:
  for item in doc['items']:
   k=(item['condition_id'],item['property_level'],item['feature_level'])
   if k not in cases:continue
   x=copy.deepcopy(item);x['global_tier']='unclassified';x['trial_origin']='existing_checked_preview'
   for field in ['graph_path','diagram_path']:x[field]=str(DATA/x[field])
   x=prepare(x,OUT);candidates.append(x)
 return {'seed':SEED,'candidates':candidates,'attempts':[],'main_data_hashes':{n:hashlib.sha256((DATA/n).read_bytes()).hexdigest() for n in ['dataset.json','global_candidates.json']},'bounds_hash':hashlib.sha256((ROOT/'local_review_decisions_Dec03.json').read_bytes()).hexdigest()}

def requests(cases):return [dict(condition_id=c,property_level=p,feature_level=f,region_count='any',global_tier='unclassified',count=sample_count(c,p,f)) for c,p,f in cases]
def report(state,specs,cases):
 reqs=requests(cases);selected,batch=select(state['candidates'],reqs,OUT,SEED,time_limit=30,grouping='local_feasibility')
 for i,x in enumerate(selected):x['item_id']=f"{x['condition_id']}_feasibility_{i+1:04d}"
 rows=[]
 for cid,p,f in cases:
  xs=[x for x in selected if (x['condition_id'],x['property_level'],x['feature_level'])==(cid,p,f)];pool=[x for x in state['candidates'] if (x['condition_id'],x['property_level'],x['feature_level'])==(cid,p,f)];attempts=[a for a in state['attempts'] if (a['condition_id'],a['property_level'],a['feature_level'])==(cid,p,f)]
  row=next(r for r in batch['settings'] if r['setting'][:3]==[cid,p,f]);rows.append(dict(condition_id=cid,property_level=p,feature_level=f,kind=cases[cid,p,f],has_valid_candidate=bool(pool),selected=len(xs),pool=len(pool),new_candidates=sum(x['trial_origin']=='new_native_trial' for x in pool),attempts=len(attempts),attempt_errors=dict(collections.Counter(a.get('error','candidate_found' if a.get('added') else 'no_matching_candidate') for a in attempts)),answer_shortfalls=row['answer_shortfalls'],region_counts=row['region_count_counts'],layout_families=row['layout_family_counts'],status='no_candidate_in_finite_search' if not pool else 'candidate_exists_but_final_quota_or_geometry_conflict' if not xs else 'feasible_with_quota_shortfalls' if row['missing_items'] else 'feasible_quota_met'))
 payload=dict(specifications=specs,items=selected,status={},stats={},scope='Upper/local-crossed feasibility only. No global simple/complex classification. Balance assessed across N for this diagnostic only; this is not the final N-stratified dataset.',global_standard_status='unclassified',selection_grouping='local_feasibility')
 dump(OUT/'dataset.json',payload);dump(OUT/'batch_report.json',batch);write_report_html(batch,OUT/'batch_report.html');dump(OUT/'conditions.json',rows)
 # Use the existing independent coordinate validator; generic local/global bookkeeping
 # is intentionally omitted from these unclassified feasibility tests.
 import validate_five_region_HK_dataset_Nov27 as validator
 with patch.object(validator,'OUT',OUT),contextlib.redirect_stdout(io.StringIO()):validation=validator.run()
 summary=dict(conditions=len(cases),conditions_with_candidate=sum(r['has_valid_candidate'] for r in rows),conditions_without_candidate=sum(not r['has_valid_candidate'] for r in rows),conditions_with_full_preview_quota=sum(r['status']=='feasible_quota_met' for r in rows),selected=len(selected),new_native_candidates=sum(x['trial_origin']=='new_native_trial' for x in state['candidates']),attempts=len(state['attempts']),validator_issues=validation['issues'],note=payload['scope'])
 dump(OUT/'summary.json',summary)
 esc=html.escape;parts=['<!doctype html><html lang="en"><meta charset="utf-8"><title>Upper and crossed-condition feasibility — Dec 4</title><style>body{font:17px/1.5 system-ui;max-width:1400px;margin:25px auto;padding:0 20px;color:#20384a}article{border:1px solid #ccd;padding:18px;width:380px}.grid{display:flex;gap:18px;flex-wrap:wrap}img{width:100%}pre{white-space:pre-wrap}section{margin:35px 0;border-top:2px solid #abc;padding-top:15px}summary{cursor:pointer}table{border-collapse:collapse}td,th{padding:7px;border:1px solid #ccd}</style><h1>Upper and crossed-condition feasibility</h1><p>'+esc(payload['scope'])+'</p><p>Actual N is shown on every example. No simple/complex thresholds are assumed. Both existing checked examples and fresh native trials are identified. Missing means not found in this finite search, not impossible. Existing minimum-area control of 0.008 is retained for new unclassified trials; all task-specific geometry/clarity filters remain active.</p><pre>'+esc(json.dumps({k:v for k,v in summary.items() if k!='validator_issues'},indent=2))+'</pre><p><a href="batch_report.html">Actual final quota/layout report</a> · <a href="conditions.json">All condition statuses</a></p><details open><summary>Jump to condition</summary><p>']
 for r in rows:parts.append('<a href="#'+esc(key(r['condition_id'],r['property_level'],r['feature_level']))+'">'+esc(key(r['condition_id'],r['property_level'],r['feature_level']))+'</a> · ')
 parts.append('</p></details>')
 for r in rows:
  cid,p,f=r['condition_id'],r['property_level'],r['feature_level'];parts.append('<section id="'+esc(key(cid,p,f))+'"><h2>'+esc(key(cid,p,f))+'</h2><p>'+esc(r['status'])+'; '+str(r['attempts'])+' fresh map attempts.</p><p>H: '+esc(specs[cid]['H'])+' · J: '+esc(specs[cid]['J'])+'</p><p>Layout families: '+esc(str(r['layout_families']))+'. Missing answer quotas: '+esc(str(r['answer_shortfalls']))+'</p><div class="grid">')
  for x in [x for x in selected if (x['condition_id'],x['property_level'],x['feature_level'])==(cid,p,f)]:
   path=OUT/x['diagram_path'];q=format_variables(format_question(x['question']));a=format_variables(x['answer']);parts.append('<article><b>'+str(x['region_count'])+' regions · unclassified</b><p>'+esc(x['trial_origin'])+' · '+esc(x['layout_metadata']['family'])+'</p><p>'+esc(q)+'</p><img loading="lazy" src="'+esc(str(path))+'"><p><b>Answer format:</b> '+esc(format_variables(answer_format(cid,x)))+'</p><details><summary>Correct answer</summary><p>'+esc(a)+'</p></details></article>')
  parts.append('</div></section>')
 parts.append('</html>');(OUT/'review.html').write_text(''.join(parts));print(json.dumps({k:v for k,v in summary.items() if k!='validator_issues'}),flush=True);return rows

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--rounds',type=int,default=1);ap.add_argument('--attempts-per-round',type=int,default=12);ap.add_argument('--seconds',type=int,default=2);ap.add_argument('--report-only',action='store_true');ap.add_argument('--only-uncovered',action='store_true');ap.add_argument('--candidate-pool-floor',type=int,default=4);a=ap.parse_args();specs=read_specs();cases=build_cases(specs);state=initialize(specs,cases)
 if a.report_only:report(state,specs,cases);return
 used={x['diagram_signature'] for x in state['candidates']};used.update(signature(json.loads((DATA/x['graph_path']).read_text())) for name in ['dataset.json','global_candidates.json'] for x in json.loads((DATA/name).read_text())['items'])
 def timeout(*_):raise TimeoutError('finite_map_timeout')
 signal.signal(signal.SIGALRM,timeout);initial=report(state,specs,cases)
 with tempfile.TemporaryDirectory(prefix='upper-feasibility-') as tmp:
  previous=os.getcwd();os.chdir(tmp)
  try:
   for round_index in range(a.rounds):
    order=sorted(cases,key=lambda k:(any((x['condition_id'],x['property_level'],x['feature_level'])==k for x in state['candidates']),k[0],str(k)))
    for number,k in enumerate(order):
     cid,p,f=k
     if a.only_uncovered and any((x['condition_id'],x['property_level'],x['feature_level'])==k for x in state['candidates']):continue
     count=sample_count(cid,p,f);weights=definition(cid,p,f);quota=apportion(weights,count,SEED+int(cid[-3:]))
     existing_attempts=sum((v['condition_id'],v['property_level'],v['feature_level'])==k for v in state['attempts'])
     for i in range(existing_attempts,existing_attempts+a.attempts_per_round):
      pool=[x for x in state['candidates'] if (x['condition_id'],x['property_level'],x['feature_level'])==k];counts=collections.Counter(primary(x) for x in pool);deficits=[c for c,q in quota.items() if q and counts[c]<q*2]
      if weights and not deficits and i>=4:break
      if not weights and len(pool)>=max(a.candidate_pool_floor,count*2) and i>=4:break
      best=min((counts[c]/quota[c] for c in deficits),default=0);target=random.Random(SEED+i+int(cid[-3:])).choice([c for c in deficits if counts[c]/quota[c]==best]) if deficits else None
      seed=SEED+list(cases).index(k)*100000+i;record=dict(condition_id=cid,property_level=p,feature_level=f,index=i,seed=seed,added=False);start=time.monotonic()
      try:
       signal.alarm(a.seconds)
       with contextlib.redirect_stdout(io.StringIO()),patch.object(DrawGraph,'DrawGraph',lambda*a:None),patch.object(Graph,'smallDist',.04),patch.object(Split,'MIN_AREA_THRESHOLD',.008):m,mode=constructor(cid,p,f,seed,i,target)
       if not GraphCheck.GraphCheck(m.vertices,m.edges,m.faces):raise ValueError('native_graph_check')
       V=MapView(m);V.seed=seed;V.global_condition='unclassified';V.c042_preserve_lower=True
       if min(V.areas.values())<.008-1e-9:raise ValueError('existing_minimum_area_control')
       n=len(V.fs);req=dict(condition_id=cid,property_level=p,feature_level=f,region_count=n,global_tier='unclassified',count=count)
       apply_targets(V,[req],{(cid,p,f,n,'unclassified'):target} if target is not None else {})
       if cid=='C-013':
        from taxonomy_geometry_20261112 import spaced_subset
        proposals=[]
        for ref in V.fs:
         picked=spaced_subset([(g,math.dist(V.centers[ref],V.centers[g])) for g in V.fs if g is not ref],p,ratio=1.2)
         if picked:proposals.append(([g for g,d in picked],ref))
        V.c013_proposals=proposals
       if hasattr(m,'c059_source_labels'):V.c059_union_candidates=[tuple(v for v in V.fs if v.letter in m.c059_source_labels)]
       if hasattr(m,'chain_source_labels'):
        V.c038_union_candidates=[tuple(v for v in V.fs if v.letter in m.chain_source_labels)];V.c038_selected_edge_ids={}
        for face in V.c038_union_candidates[0]:
         es=[e for e in V.edges[face] if all(abs(v.p.y-m.chain_line_y(v.p.x))<1e-8 for v in (e['a'],e['b']))];V.c038_selected_edge_ids[face.letter]=frozenset((es[0]['a'].num,es[0]['b'].num))
       graph={'bounds':[1,1],'vertices':[{'id':v.num,'x':v.p.x,'y':v.p.y} for v in m.vertices],'regions':[{'label':v.letter,'vertex_ids':[z.num for z in boundary(v)],'corner_vertex_ids':[z.num for z in V.cv[v]]} for v in V.fs],'generation_trace':m.generation_trace};sig=signature(graph)
       if sig in used:raise ValueError('geometry_already_used')
       match=None
       for x in stream(V,specs,{cid:[(p,f)]}):
        if not extra_controls(x,graph):continue
        if target is not None and primary(x)!=target:continue
        match=x;break
       if match is None:raise ValueError('no_matching_candidate_under_existing_filters')
       signal.alarm(0)
       with contextlib.redirect_stdout(io.StringIO()):DrawGraph.DrawGraph(m.faces,1,1)
       stem=f'{cid.replace("-","")}_{seed}';dump(OUT/f'graphs/{stem}.json',graph);(OUT/f'images/{stem}.png').write_bytes(Path('Attempt1_color.png').read_bytes());used.add(sig)
       match.update(global_tier='unclassified',trial_origin='new_native_trial',diagram_seed=seed,region_count=n,interior_vertex_count=sum(insideframe(v) for v in m.vertices),construction_mode=mode,sampling_policy=mode,graph_path=f'graphs/{stem}.json',diagram_path=f'images/{stem}.png',generation_controls={'minimum_region_area':.008},item_id=f'{cid}_{seed}')
       state['candidates'].append(prepare(match,OUT,graph));record.update(added=True,mode=mode,region_count=n,answer=match['answer'])
      except (ValueError,AssertionError,ZeroDivisionError,StopIteration,TimeoutError,IndexError,AttributeError) as e:record['error']=str(e) or type(e).__name__
      finally:signal.alarm(0)
      record['seconds']=round(time.monotonic()-start,3);state['attempts'].append(record)
     dump(OUT/'state.json',state)
     if (number+1)%10==0:print('Progress',number+1,'/',len(cases),'new',sum(x['trial_origin']=='new_native_trial' for x in state['candidates']),'attempts',len(state['attempts']),flush=True)
    report(state,specs,cases)
  finally:os.chdir(previous)
 for name,digest in state['main_data_hashes'].items():assert hashlib.sha256((DATA/name).read_bytes()).hexdigest()==digest,'Main dataset changed'
 assert hashlib.sha256((ROOT/'local_review_decisions_Dec03.json').read_bytes()).hexdigest()==state['bounds_hash'],'Adopted bounds changed'
if __name__=='__main__':main()
