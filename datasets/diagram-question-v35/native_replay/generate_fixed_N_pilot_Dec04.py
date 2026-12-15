"""Bounded, independent fixed-N pilot; relative structure labels are provisional."""
import probe_upper_feasibility_Dec04 as P
from probe_upper_feasibility_Dec04 import *
OUT=ROOT/'outputs/fixed_N_pilot_Dec04';SEED=612044000
PLAN={
'C-002':[5,12,20],'C-003':[5,11,17],'C-005':[5,8,11],
'C-011':[8,14,11],'C-013':[8,11,14],'C-016':[5,8,11],
'C-017':[8,14,20],'C-021':[5,8,12],'C-027':[5,11,20],
'C-030':[8,14,20],'C-032':[5,8,17],'C-043':[8,11,14],
'C-044':[8,14,20],'C-055':[8,11,14],'C-058':[5,11,17],
'C-073':[5,11,17],'C-090':[5,11,17],'C-100':[8,11,14],
'C-109':[8,11,17],'C-115':[5,11,17]}
P.OUT=OUT

def build_cases(specs):
 cases={}
 for cid in PLAN:
  row=specs[cid];ps,fs=levels(row['I']),levels(row['K']);mid=lambda vs:None if vs[0] is None else (vs[0]+vs[-1]+1)//2
  slots=[(ps[0],fs[0]),(row.get('_review_middle_property',mid(ps)),row.get('_review_middle_feature',mid(fs))),(ps[-1],fs[-1])]
  for j,(p,f) in enumerate(slots):cases[cid,p,f]=['lower','middle','upper'][j]
 return cases
def initialize(specs,cases):
 OUT.mkdir(exist_ok=True);(OUT/'graphs').mkdir(exist_ok=True);(OUT/'images').mkdir(exist_ok=True)
 if (OUT/'state.json').exists():return json.loads((OUT/'state.json').read_text())
 return dict(seed=SEED,candidates=[],attempts=[],main_data_hashes={n:hashlib.sha256((DATA/n).read_bytes()).hexdigest() for n in ['dataset.json','global_candidates.json']},bounds_hash=hashlib.sha256((ROOT/'local_review_decisions_Dec03.json').read_bytes()).hexdigest())
def constructor(cid,p,f,seed,i,target):
 cases=list(build_cases(read_specs()));j=next(j for j,k in enumerate(cases) if k==(cid,p,f))%3;n=PLAN[cid][j]
 tier='simple' if i%2==0 else 'complex'
 if cid=='C-090' and p==8 and i%3!=2:
  from constructive_pilot_widest_Dec04 import make_map as build
  return build(seed,n,tier,8),'protected_eight_vertices_'+tier
 if cid=='C-100' and p==4:
  from constructive_pilot_four_contacts_Dec04 import make_map as build
  return build(seed,n,tier,4),'varied_four_contacts_'+tier
 if cid=='C-021' and p in (6,10) and i%3!=2:
  from constructive_pilot_widest_Dec04 import make_map as build
  return build(seed,n,tier,int(p)),'protected_widest_'+tier
 if cid=='C-055' and p==7 and i%3!=2:
  from constructive_pilot_centroid_neighbors_Dec04 import make_map as build
  return build(seed,tier),'directed_centroid_neighbors_'+tier
 if n>=11 and i%3==2:
  from constructive_pilot_balanced_partitions_Dec04 import make_map as build
  return build(seed,n,tier),'large_face_native_'+tier
 if cid=='C-002' and n==20 and i>=12:
  from constructive_pilot_count_grid_Dec04 import make_map as build
  return build(seed,n,tier),'supplemental_count_grid_'+tier
 if cid in {'C-073','C-115'} and i%3!=2:
  from constructive_C059_cross_Dec04 import make_map as build
  from pilot_background_proposals_Dec04 import split_background
  import BuildRandomMap as B
  with patch.object(B,'RandomlySplitEE',lambda face:split_background(face,path=tier=='complex')):
   return build(seed,2,int(p),tier,n),'directed_union_'+tier
 if cid=='C-100' and i%3!=2:
  from constructive_C100_six_Dec04 import make_map as build
  return build(seed,n,tier,int(p)),'directed_contacts_'+tier
 if cid in {'C-005','C-011'} and p in (7,12) and i%3!=2:
  from constructive_upper_counts_Dec04 import make_map as build
  from pilot_background_proposals_Dec04 import split_background
  import BuildRandomMap as B
  with patch.object(B,'RandomlySplitEE',lambda face:split_background(face,path=tier=='complex')):
   return build(seed,pieces=2,total=int(p)*2,n=n,varied_turns=True),'directed_boundary_counts'
 if cid=='C-013' and i%3!=2:
  from constructive_feasibility_bands_Dec04 import make_map as build
  import BuildRandomMap as B
  if tier=='complex':
   original=B.RandomlySplitEEPath
   with patch.object(B,'RandomlySplitEE',lambda face:original(face,'current')):return build(seed,'centroid',None,n),'graded_bands_path'
  return build(seed,'centroid',None,n),'graded_bands_straight'
 mode=(['straight','protected','straight'][i//2%3] if tier=='simple' else ['global_complex_early','three_bends','global_complex'][i//2%3])
 return make_map(seed,mode,n),mode

def has_pair(pool):
 if not pool:return False
 low=min(pool,key=lambda x:tuple(x['layout_metadata'][k] for k in ['internal_vertices','internal_bends','concave_corners']))['layout_metadata']
 return any(all(x['layout_metadata'][k]>=low[k] for k in ['internal_vertices','internal_bends']) and any(x['layout_metadata'][k]>low[k] for k in ['internal_vertices','internal_bends']) for x in pool)

def report(state,specs,cases):
 import validate_five_region_HK_dataset_Nov27 as validator
 # Validate the full candidate pool independently before structural selection.
 dump(OUT/'dataset.json',dict(specifications=specs,items=state['candidates'],status={},stats={}))
 with patch.object(validator,'OUT',OUT),contextlib.redirect_stdout(io.StringIO()):audit=validator.run()
 bad={x['item_id'] for x in state['candidates'] if any(issue.startswith(x['item_id']+':') for issue in audit['issues'])}
 if audit['issues'] and not bad:raise ValueError('Unattributed independent validation failure: '+str(audit['issues']))
 if bad:
  state.setdefault('quarantined_validation_failures',[]).extend(audit['issues'])
  state['candidates']=[x for x in state['candidates'] if x['item_id'] not in bad]
  dump(OUT/'state.json',state)
 selected=[];rows=[];esc=html.escape
 for k,level in cases.items():
  cid,p,f=k;pool=[x for x in state['candidates'] if (x['condition_id'],x['property_level'],x['feature_level'])==k]
  score=lambda x:tuple(x['layout_metadata'][v] for v in ['internal_vertices','internal_bends','concave_corners'])
  low=min(pool,key=score) if pool else None
  high=None
  if low:
   lm=low['layout_metadata'];eligible=[x for x in pool if x is not low and x['layout_metadata']['internal_vertices']>=lm['internal_vertices'] and x['layout_metadata']['internal_bends']>=lm['internal_bends'] and (x['layout_metadata']['internal_vertices']>lm['internal_vertices'] or x['layout_metadata']['internal_bends']>lm['internal_bends'])]
   high=max(eligible,key=score) if eligible else None
  pair=[]
  for tier,x in [('simple',low),('complex',high)]:
   if x:
    x=copy.deepcopy(x);x['global_tier']='unclassified';x['pilot_structure']=tier;x['pair_id']=key(cid,p,f);x['local_level']=level;selected.append(x);pair.append(x)
  attempts=[a for a in state['attempts'] if (a['condition_id'],a['property_level'],a['feature_level'])==k]
  rows.append(dict(condition_id=cid,property_level=p,feature_level=f,local_level=level,N=PLAN[cid][['lower','middle','upper'].index(level)],candidate_count=len(pool),selected=len(pair),status='paired' if high else 'complex_partner_not_found' if low else 'no_valid_candidate_in_budget',errors=dict(collections.Counter(a.get('error','candidate_found') for a in attempts))))
 payload=dict(specifications=specs,items=selected,status={},stats={},scope='Pilot: bounded relative structural pairing at fixed N; no calibrated global thresholds. Not a balanced full dataset.')
 dump(OUT/'dataset.json',payload);dump(OUT/'conditions.json',rows)
 import validate_five_region_HK_dataset_Nov27 as validator
 with patch.object(validator,'OUT',OUT),contextlib.redirect_stdout(io.StringIO()):validation=validator.run()
 summary=dict(question_types_attempted=len(PLAN),question_types_with_examples=len({x['condition_id'] for x in selected}),question_types_with_complete_pair=len({r['condition_id'] for r in rows if r['status']=='paired'}),active_question_types=len(specs),selected_examples=len(selected),complete_pairs=sum(v==2 for v in collections.Counter(x['pair_id'] for x in selected).values()),planned_settings_with_pair=sum(r['status']=='paired' for r in rows),planned_pairs=len(rows),attempts=len(state['attempts']),candidate_pool=len(state['candidates']),N_range=[5,20],actual_N=sorted(set(x['region_count'] for x in selected)),layout_families=dict(collections.Counter(x['layout_metadata']['family'] for x in selected)),answers_by_type={cid:dict(collections.Counter(x['answer'] for x in selected if x['condition_id']==cid)) for cid in PLAN},validator_issues=validation['issues'])
 summary['quarantined_validation_failures']=state.get('quarantined_validation_failures',[])
 summary['unpaired_examples']=sum(v==1 for v in collections.Counter(x['pair_id'] for x in selected).values())
 summary['generation_seconds']=round(sum(a['seconds'] for a in state['attempts']),2)
 dump(OUT/'summary.json',summary)
 status_text={'paired':'Complete pair','complex_partner_not_found':'Incomplete: complex candidate not found','no_valid_candidate_in_budget':'Missing: neither candidate found within the search budget'}
 parts=['<!doctype html><html lang="en"><meta charset="utf-8"><title>Fixed-N pilot — Dec 4</title><style>body{font:17px/1.5 system-ui;max-width:1050px;margin:25px auto;padding:20px;color:#20384a}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px}article{padding:15px;border:1px solid #ccd}img{display:block;width:100%;max-width:360px;margin:12px auto}section{border-top:2px solid #abc;margin:30px 0}pre{white-space:pre-wrap}.missing{background:#fff3df;border:2px dashed #b7832b}.warning{background:#fff3df;padding:12px}td,th{padding:6px;border:1px solid #ccd}table{border-collapse:collapse}@media(max-width:700px){.grid{grid-template-columns:1fr}}</style><h1>Fixed-N pilot</h1><p><b>Coverage: '+str(len(PLAN))+' of '+str(len(specs))+' active question types attempted, with three local settings per type (60 planned settings). This is a selected subset, not an all-type pilot.</b></p><p>Each setting has at most one simple and one complex candidate, holding question type, local setting and N fixed. Missing slots remain visible.</p><p>Simple and complex are provisional structural labels.</p><p>N is the number of regions in a diagram. In this initial pilot, N varies across settings and is held fixed within each simple/complex pair. Bounds and task filters are unchanged. Answer balance is not guaranteed in this small preview.</p><p><b>'+str(len(selected))+' examples; '+str(summary['complete_pairs'])+' complete settings; '+str(summary['unpaired_examples'])+' settings with one candidate; '+str(sum(r['selected']==0 for r in rows))+' settings with neither candidate.</b></p><details><summary>Generation and validation details</summary><pre>'+esc(json.dumps({k:v for k,v in summary.items() if k!='answers_by_type'},indent=2))+'</pre></details><details><summary>Actual answer distributions</summary><pre>'+esc(json.dumps(summary['answers_by_type'],indent=2))+'</pre></details><h2>Coverage by question type</h2><table><tr><th>Question type</th><th>Local complexity: lower</th><th>Local complexity: middle</th><th>Local complexity: upper</th></tr>']
 for cid in PLAN:
  parts.append('<tr><td>'+esc(cid)+'</td>')
  for r in [r for r in rows if r['condition_id']==cid]:parts.append('<td><a href="#'+esc(key(cid,r['property_level'],r['feature_level']))+'">'+esc('Local '+ '/'.join(str(v) for v in [r['property_level'],r['feature_level']] if v is not None)+': '+status_text[r['status']])+'</a> · N='+str(r['N'])+'</td>')
  parts.append('</tr>')
 parts.append('</table>')
 for r in rows:
  cid,p,f=r['condition_id'],r['property_level'],r['feature_level'];parts.append('<section id="'+esc(key(cid,p,f))+'"><h2>'+esc(cid+' · '+r['local_level']+' · N='+str(r['N']))+'</h2><p>'+esc(status_text[r['status']])+'; '+str(r['candidate_count'])+' valid candidates in the search pool.</p><p><b>Local workload:</b> '+esc('; '.join(str(specs[cid][label])+' = '+str(value) for label,value in [('H',p),('J',f)] if value is not None))+'</p><p>Combination: '+esc(__import__('question_combination_labels').combination_text(specs[cid]))+'</p>')
  if cid=='C-002' and r['N']==20:parts.append('<p class="warning"><b>Layout quality concern:</b> these supplemental candidates use a regular grid and a grid with bent boundaries. They pass geometry checks but are highly templated; they remain review candidates, not approved examples of diverse layouts.</p>')
  parts.append('<div class="grid">')
  for tier in ['simple','complex']:
   x=next((x for x in selected if (x['condition_id'],x['property_level'],x['feature_level'])==(cid,p,f) and x['pilot_structure']==tier),None)
   if x is None:
    parts.append('<article class="missing"><h3>'+tier+'</h3><p><b>Not found within this bounded search.</b></p><p>No replacement or relaxed filter was used. This is not a claim that the setting is impossible.</p></article>');continue
   m=x['layout_metadata'];parts.append('<article><h3>'+tier+'</h3><p>'+str(x['region_count'])+' regions; '+str(m['internal_vertices'])+' internal vertices; '+str(m['internal_bends'])+' internal bends; '+esc(m['family'])+'</p><p>'+esc(format_variables(format_question(x['question'])))+'</p><img loading="lazy" src="'+esc(x['diagram_path'])+'"><p>Answer format: '+esc(format_variables(answer_format(cid,x)))+'</p><details><summary>Correct answer</summary>'+esc(format_variables(x['answer']))+'</details></article>')
  parts.append('</div><details><summary>Search outcomes</summary><pre>'+esc(json.dumps(r['errors'],indent=2))+'</pre></details></section>')
 (OUT/'review.html').write_text(''.join(parts)+'</html>');print(json.dumps(summary),flush=True);return rows

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--rounds',type=int,default=1);ap.add_argument('--attempts-per-round',type=int,default=12);ap.add_argument('--seconds',type=int,default=2);ap.add_argument('--report-only',action='store_true');ap.add_argument('--only-uncovered',action='store_true');ap.add_argument('--only-incomplete',action='store_true');ap.add_argument('--candidate-pool-floor',type=int,default=4);a=ap.parse_args();specs=read_specs();cases=build_cases(specs);state=initialize(specs,cases)
 if a.report_only:report(state,specs,cases);return
 used={x['diagram_signature'] for x in state['candidates']};used.update(signature(json.loads((DATA/x['graph_path']).read_text())) for name in ['dataset.json','global_candidates.json'] for x in json.loads((DATA/name).read_text())['items'])
 def timeout(*_):raise TimeoutError('finite_map_timeout')
 signal.signal(signal.SIGALRM,timeout);initial=[]
 with tempfile.TemporaryDirectory(prefix='upper-feasibility-') as tmp:
  previous=os.getcwd();os.chdir(tmp)
  try:
   for round_index in range(a.rounds):
    order=sorted(cases,key=lambda k:(any((x['condition_id'],x['property_level'],x['feature_level'])==k for x in state['candidates']),k[0],str(k)))
    for number,k in enumerate(order):
     cid,p,f=k
     if a.only_uncovered and any((x['condition_id'],x['property_level'],x['feature_level'])==k for x in state['candidates']):continue
     if a.only_incomplete and has_pair([x for x in state['candidates'] if (x['condition_id'],x['property_level'],x['feature_level'])==k]):continue
     count=8;weights={};quota={}
     existing_attempts=sum((v['condition_id'],v['property_level'],v['feature_level'])==k for v in state['attempts'])
     for i in range(existing_attempts,existing_attempts+a.attempts_per_round):
      pool=[x for x in state['candidates'] if (x['condition_id'],x['property_level'],x['feature_level'])==k];counts=collections.Counter(primary(x) for x in pool);deficits=[c for c,q in quota.items() if q and counts[c]<q*2]
      if a.only_incomplete and has_pair(pool):break
      if weights and not deficits and i>=4:break
      if not a.only_incomplete and not weights and len(pool)>=max(a.candidate_pool_floor,count*2) and i>=4:break
      best=min((counts[c]/quota[c] for c in deficits),default=0);target=random.Random(SEED+i+int(cid[-3:])).choice([c for c in deficits if counts[c]/quota[c]==best]) if deficits else None
      seed=SEED+list(cases).index(k)*100000+i;record=dict(condition_id=cid,property_level=p,feature_level=f,index=i,seed=seed,added=False);start=time.monotonic()
      try:
       signal.alarm(a.seconds)
       with contextlib.redirect_stdout(io.StringIO()),patch.object(DrawGraph,'DrawGraph',lambda*a:None),patch.object(Graph,'smallDist',.04),patch.object(Split,'MIN_AREA_THRESHOLD',.008):m,mode=constructor(cid,p,f,seed,i,target)
       if not GraphCheck.GraphCheck(m.vertices,m.edges,m.faces):raise ValueError('native_graph_check')
       V=MapView(m);V.seed=seed;V.global_condition='unclassified';V.c042_preserve_lower=True
       if min(V.areas.values())<.008-1e-9:raise ValueError('existing_minimum_area_control')
       n=len(V.fs)
       if n!=PLAN[cid][list(cases).index(k)%3]:raise ValueError('fixed_N_mismatch')
       req=dict(condition_id=cid,property_level=p,feature_level=f,region_count=n,global_tier='unclassified',count=count)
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
     if True:print('Progress',number+1,'/',len(cases),'new',sum(x['trial_origin']=='new_native_trial' for x in state['candidates']),'attempts',len(state['attempts']),flush=True)
    report(state,specs,cases)
  finally:os.chdir(previous)
 for name,digest in state['main_data_hashes'].items():assert hashlib.sha256((DATA/name).read_bytes()).hexdigest()==digest,'Main dataset changed'
 assert hashlib.sha256((ROOT/'local_review_decisions_Dec03.json').read_bytes()).hexdigest()==state['bounds_hash'],'Adopted bounds changed'

if __name__=='__main__':main()
