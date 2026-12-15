"""Plan missing exact cells and missing answer categories without changing quotas."""
from pathlib import Path
import json,collections,math,os
ROOT=Path(__file__).resolve().parent;P=ROOT/'outputs/full_dataset_Dec12'
def cell(x):return tuple(x[k] for k in ['condition_id','property_level','feature_level','region_count','global_tier'])
def group(k):return k[:3]+(k[4],)
def live():
 r=json.loads((P/'batch_report.json').read_text());return r,{cell(x['request']) for x in r['missing']},{tuple(x['group']):x['answer_shortfalls'] for x in r['distributions']}
def active(request,category):
 _,missing,short=live();k=cell(request);return k in missing and (category is None or short.get(group(k),{}).get(category,0)>0)
if __name__=='__main__':
 r,missing,short=live();pool=json.loads((P/'candidate_pool.json').read_text());selected=json.loads((P/'dataset.json').read_text())['items'];used={x['diagram_signature'] for x in selected};partners={cell(x):x for x in selected};proofs=json.loads((P/'availability_proofs_Dec13.json').read_text());available=set()
 pending=[]
 control=json.loads((P/'adaptive_sampling_control.json').read_text())
 for name in control.get('validated_review_packages',[]):
  q=ROOT/name
  if q.exists():
   data=json.loads(q.read_text())
   if not data['validation']['issues']:pending.extend(data['items'])
 for x in pool['items']+pending:
  k=cell(x)
  if x['diagram_signature'] in used:continue
  other=partners.get(k[:4]+(('simple' if k[4]=='complex' else 'complex'),));gap=math.ceil(.75*k[3])
  if other and (x['interior_vertex_count']-other['interior_vertex_count'] if k[4]=='complex' else other['interior_vertex_count']-x['interior_vertex_count'])<gap:continue
  available.add((k,x['answer_quota_category']))
 # Match pending exact cells to category slots before reserving cross-N demand.
 reserved_counts=collections.Counter();by_group=collections.defaultdict(list)
 for k,category in available:by_group[group(k)].append((k,category))
 for g,entries in by_group.items():
  options=collections.defaultdict(set)
  for k,category in entries:options[category].add(k)
  slots=[(category,j) for category,count in short.get(g,{}).items() for j in range(count)];assigned={}
  def assign(slot,seen):
   for k in sorted(options[slot[0]],key=str):
    if k in seen:continue
    seen.add(k)
    if k not in assigned or assign(assigned[k],seen):assigned[k]=slot;return True
   return False
  for slot in sorted(slots,key=lambda z:len(options[z[0]])):assign(slot,set())
  for slot in assigned.values():reserved_counts[g,slot[0]]+=1
 residual={(g,category):max(0,count-reserved_counts[g,category]) for g,categories in short.items() for category,count in categories.items()}
 registry=json.loads((P/'certified_augmentation_profiles_v138.json').read_text())['profiles']
 quota_targets={tuple(d['group']):d['answer_targets'] for d in r['distributions']}
 failure_path=ROOT/'outputs/augmentation_bulk_v138_Dec14/failure_ledger.json';failures=json.loads(failure_path.read_text()) if failure_path.exists() else {}
 import hashlib
 source_index=collections.defaultdict(list)
 for x in pool['items']+pending:source_index[cell(x)[:4]].append(x)
 from quota_gain_planning_v132_Dec14 import GainPlanner
 frozen_plan=json.loads((P/'plan.json').read_text());gain=GainPlanner(frozen_plan,r,pool['items']+pending);(P/'necessary_count_and_quota_gain_v132.json').write_text(json.dumps(gain.report(frozen_plan),indent=2))
 certified={tuple(x['profile']) for x in registry};all_jobs=[];skipped=collections.Counter()
 for request in json.loads((P/'plan.json').read_text())['requests']:
  k=cell(request);c,p,f,n,tier=k
  if gain.impossible(request) or json.dumps(k,separators=(',',':')) in proofs:continue
  partner=partners.get(k[:4]+(('simple' if tier=='complex' else 'complex'),));simple_max=math.floor(2.5*n+1)-math.ceil(.75*n);complex_min=math.ceil(2.5*n-1-1e-9)
  if partner:
   if tier=='complex':complex_min=max(complex_min,partner['interior_vertex_count']+math.ceil(.75*n))
   else:simple_max=min(simple_max,partner['interior_vertex_count']-math.ceil(.75*n))
  categories={c:max(v, len([z for z in missing if group(z)==group(k)])) for c,v in short.get(group(k),{}).items()} if quota_targets.get(group(k),{}) else {None:1}
  if k in missing and any(short.get(group(k),{}).values()):categories.update({c:max(1,count) for c,count in quota_targets.get(group(k),{}).items()})
  for category,count in categories.items():
   if category is None and k not in missing:continue
   if category is not None and (count<=0 or partners.get(k,{}).get('answer_quota_category')==category or k not in missing and short.get(group(k),{}).get(category,0)<=0):continue
   if (k,category) in available:continue
   expected_gain=gain.score(k,category,missing)
   if expected_gain<=0:skipped['no_quota_matching_or_geometry_gain']+=1;continue
   candidates=[]
   for delta,module in [(d,'constructive_native_free_growth_v140_Dec14' if d<0 else 'constructive_native_new_references_v135_Dec14' if d==0 else 'constructive_native_free_coarsen_v137_Dec14') for d in (-1,-2,1,2,0)]:
    sn=n+delta
    if not 5<=sn<=20:continue
    for source in source_index[(c,p,f,sn)]:
     v=source['interior_vertex_count']
     if tier=='complex' and (delta<0 and v+14*abs(delta)<complex_min or delta>0 and v<complex_min):continue
     if tier=='simple' and (delta<0 and v>simple_max or delta>0 and v-simple_max>10*delta):continue
     context=hashlib.sha256((source['diagram_signature']+json.dumps(source['question_inputs'],sort_keys=True)).encode()).hexdigest()[:24]
     key=json.dumps([*k,category,module,context,simple_max if tier=='simple' else complex_min],separators=(',',':'))
     if failures.get(key,0)>=2:continue
     score=(abs(v-(complex_min+2.5*delta)) if tier=='complex' else v)+failures.get(key,0)*3+abs(delta)*.1+(5 if source['answer_quota_category']!=category else 0)
     candidates.append((score,source,module,context,sn))
   candidates.sort(key=lambda x:x[0])
   if not candidates:skipped['no_untried_adjacent_source']+=1;continue
   _,source,module,context,sn=candidates[0];profile=(c,p,f,tier,category)
   target=dict(request,_target_category=category,_recipe_module=module,_source_graph=str(P/source['graph_path']),_source_item_id=source['item_id'],_source_inputs=source['question_inputs'],_source_evidence=source.get('evidence',{}),_reroute_source_signature=source['diagram_signature'],_source_context_signature=context,_source_N=sn,_simple_max_iv=simple_max,_complex_min_iv=complex_min,_exploratory_profile=profile not in certified,_quota_gain_score=expected_gain)
   all_jobs.append(dict(request=target,category=category,missing_category_count=count))
 residual={(g,c):max(v, len([z for z in missing if group(z)==g])) for g,cats in quota_targets.items() for c,v in cats.items() if any(short.get(g,{}).values())}
 diagnosis=json.loads((P/'remaining_diagnosis_v38_Dec14.json').read_text());reason={tuple(x['setting']):x['reason'] for x in diagnosis['settings']}
 def rank(x):
  a=x['request'];return (-a.get('_quota_gain_score',0),0 if cell(a) not in missing else 1,{'answer_quota':0,'pair_gap':1,'geometry_in_use':2,'no_candidate':3}.get(reason.get(cell(a)),4),abs(a['region_count']-14),-x['missing_category_count'],a['condition_id'],a['property_level'] or -1,a['feature_level'] or -1)
 known=sorted([x for x in all_jobs if not x['request']['_exploratory_profile']],key=rank);unknown=sorted([x for x in all_jobs if x['request']['_exploratory_profile']],key=rank);explore=[];seen=set()
 for x in unknown:
  a=x['request'];profile=(*group(cell(a)),a['_target_category'])
  if profile in seen:continue
  seen.add(profile);explore.append(x)
  if len(explore)>=35:break
 # Interleave types so late stream sections and rare local settings are not starved.
 by_type=collections.defaultdict(list)
 for x in known:by_type[x['request']['condition_id']].append(x)
 jobs=[]
 while by_type and len(jobs)<85:
  for c in list(by_type):
   jobs.append(by_type[c].pop(0))
   if not by_type[c]:del by_type[c]
   if len(jobs)>=85:break
 jobs+=explore[:max(0,120-len(jobs))]
 out=dict(exploratory_jobs=len(explore),supported_source_jobs=len(all_jobs),report_at=r['updated_at'],accepted_snapshot=r['accepted_items'],jobs=jobs,category_residuals=[dict(group=list(g),category=c,count=count) for (g,c),count in residual.items()],skipped=dict(skipped),policy='Only currently missing exact settings and final answer categories; one valid candidate reserves an exact setting/category until formal selection.')
 target=P/'live_targets_v138.json';temporary=target.with_suffix('.'+str(os.getpid())+'.tmp');temporary.write_text(json.dumps(out,indent=2));temporary.replace(target);print('Live target jobs',len(jobs),'skipped',dict(skipped))
