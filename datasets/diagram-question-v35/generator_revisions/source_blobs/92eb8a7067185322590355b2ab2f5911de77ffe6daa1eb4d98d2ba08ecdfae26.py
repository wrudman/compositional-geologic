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
 registry=json.loads((P/'certified_focus_profiles_v34.json').read_text())['profiles']
 quota_targets={tuple(d['group']):d['answer_targets'] for d in r['distributions']}
 failure_path=ROOT/'outputs/focus_bulk_v34_Dec13/failure_ledger.json';failures=json.loads(failure_path.read_text()) if failure_path.exists() else {}
 jobs=[];skipped=collections.Counter()
 for m in r['missing']:
  request=m['request'];k=cell(request);c,p,f,n,tier=k
  if json.dumps(k,separators=(',',':')) in proofs:continue
  categories=short.get(group(k),{}) if quota_targets.get(group(k),{}) else {None:1}
  for category,count in categories.items():
   options=[q for q in registry if q['profile']==[c,p,f,tier,category]]
   if not options:continue
   def minimum_n(q):
    kind=q['recipe']
    if kind=='ranked_ring':return int(p)+1
    if kind=='point_ring':return int(p)+7
    if kind=='reserved':return int(p)+int(f)+2 if c=='C-120' else (6 if p==2 else int(p)+2) if c=='C-057' else (14 if f==4 else 16)
    if kind=='frontloaded':return int(p)+1 if c=='C-121' else int(f)+4+int(p)-2 if c=='C-099' else int(p)+(3 if f==2 else 8 if f==7 else 5)
    if kind=='two_hub':return int(f)+4+int(p)-2
    if kind=='bridge':return int(p)+(3 if f==2 else 8 if f==7 else 5)
    if kind=='all_two':return 5 if p==2 else int(p)+1
    if kind=='answer_three':return 13 if f==4 else 15
    return int(p)+int(f)+1
   options=[q for q in options if n>=minimum_n(q)]
   if not options:continue
   options=[q for q in options if failures.get(json.dumps([*k,category,q['module']],separators=(',',':')),0)<4]
   if not options:skipped['recipe_failure_budget_exhausted']+=1;continue
   if category is not None and residual.get((group(k),category),0)<=0:skipped['category_demand_already_reserved_across_N']+=1;continue
   if (k,category) in available:skipped['already_has_unused_pair_compatible_candidate']+=1;continue
   target=dict(request,_target_category=category,_recipe_module=options[0]['module'])
   if options[0].get('base_module'):target['_base_recipe_module']=options[0]['base_module']
   jobs.append(dict(request=target,category=category,missing_category_count=residual.get((group(k),category),1)))
 priority={'C-121':0,'C-100':1,'C-009':1,'C-097':1}
 jobs.sort(key=lambda x:(priority.get(x['request']['condition_id'],2),x['request']['global_tier']!='complex',x['request']['property_level']!=2,-x['missing_category_count'],x['request']['region_count'],x['request']['feature_level']))
 out=dict(report_at=r['updated_at'],accepted_snapshot=r['accepted_items'],jobs=jobs,category_residuals=[dict(group=list(g),category=c,count=count) for (g,c),count in residual.items()],skipped=dict(skipped),policy='Only currently missing exact settings and final answer categories; one valid candidate reserves an exact setting/category until formal selection.')
 target=P/'live_targets_v34.json';temporary=target.with_suffix('.'+str(os.getpid())+'.tmp');temporary.write_text(json.dumps(out,indent=2));temporary.replace(target);print('Live target jobs',len(jobs),'skipped',dict(skipped))
