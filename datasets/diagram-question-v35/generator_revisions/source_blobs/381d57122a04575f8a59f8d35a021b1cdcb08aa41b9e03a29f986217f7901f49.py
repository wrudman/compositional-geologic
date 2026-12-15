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
  if k not in missing or x['diagram_signature'] in used:continue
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
 registry=json.loads((P/'certified_retess_profiles_v72.json').read_text())['profiles']
 quota_targets={tuple(d['group']):d['answer_targets'] for d in r['distributions']}
 failure_path=ROOT/'outputs/retess_bulk_v72_Dec14/failure_ledger.json';failures=json.loads(failure_path.read_text()) if failure_path.exists() else {}
 sources=collections.defaultdict(list)
 for x in pool['items']:sources[(cell(x)[:4],x['answer_quota_category'])].append(x)
 jobs=[];skipped=collections.Counter()
 for m in r['missing']:
  request=m['request'];k=cell(request);c,p,f,n,tier=k
  if json.dumps(k,separators=(',',':')) in proofs:continue
  partner=partners.get(k[:4]+(('simple' if tier=='complex' else 'complex'),));simple_max=math.floor(2.5*n+1)-math.ceil(.75*n);complex_min=math.ceil(2.5*n-1-1e-9)
  if partner:
   if tier=='complex':complex_min=max(complex_min,partner['interior_vertex_count']+math.ceil(.75*n))
   else:simple_max=min(simple_max,partner['interior_vertex_count']-math.ceil(.75*n))
  categories=short.get(group(k),{}) if quota_targets.get(group(k),{}) else {None:1}
  for category,count in categories.items():
   options=[q for q in registry if q['profile']==[c,p,f,tier,category]]
   if not options:continue
   if category is not None and residual.get((group(k),category),0)<=0:skipped['category_already_reserved']+=1;continue
   if (k,category) in available:skipped['already_has_unused_pair_compatible_candidate']+=1;continue
   candidates=list(sources[(k[:4],category)])
   candidates.sort(key=lambda x:(abs(x['interior_vertex_count']-(complex_min if tier=='complex' else 0))));chosen=None;seen=set()
   for source in candidates:
    sig=source['diagram_signature']
    if sig in seen:continue
    seen.add(sig)
    failure_key=json.dumps([*k,category,options[0]['module'],sig],separators=(',',':'))
    if failures.get(failure_key,0)>=1:continue
    chosen=source;break
   if chosen is None:skipped['no_untried_source_geometry']+=1;continue
   target=dict(request,_target_category=category,_recipe_module=options[0]['module'],_source_graph=str(P/chosen['graph_path']),_source_item_id=chosen['item_id'],_source_inputs=chosen['question_inputs'],_source_evidence=chosen.get('evidence',{}),_reroute_source_signature=chosen['diagram_signature'],_simple_max_iv=simple_max,_complex_min_iv=complex_min)
   jobs.append(dict(request=target,category=category,missing_category_count=residual.get((group(k),category),1)))
 diagnosis=json.loads((P/'remaining_diagnosis_v38_Dec14.json').read_text());reason={tuple(x['setting']):x['reason'] for x in diagnosis['settings']};priority={}
 jobs.sort(key=lambda x:({'answer_quota':0,'pair_gap':1,'geometry_in_use':2,'no_candidate':3}.get(reason.get(cell(x['request'])),4),x['request']['global_tier']!='complex',x['request']['property_level']!=2,-x['missing_category_count'],x['request']['region_count'],(x['request']['feature_level'] if x['request']['feature_level'] is not None else -1)))
 out=dict(report_at=r['updated_at'],accepted_snapshot=r['accepted_items'],jobs=jobs,category_residuals=[dict(group=list(g),category=c,count=count) for (g,c),count in residual.items()],skipped=dict(skipped),policy='Only currently missing exact settings and final answer categories; one valid candidate reserves an exact setting/category until formal selection.')
 target=P/'live_targets_v72.json';temporary=target.with_suffix('.'+str(os.getpid())+'.tmp');temporary.write_text(json.dumps(out,indent=2));temporary.replace(target);print('Live target jobs',len(jobs),'skipped',dict(skipped))
