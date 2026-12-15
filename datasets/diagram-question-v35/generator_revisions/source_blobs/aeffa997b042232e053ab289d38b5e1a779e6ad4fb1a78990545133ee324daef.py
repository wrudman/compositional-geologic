"""Plan missing exact cells and missing answer categories without changing quotas."""
from pathlib import Path
import json,collections,math
ROOT=Path(__file__).resolve().parent;P=ROOT/'outputs/full_dataset_Dec12'
def cell(x):return tuple(x[k] for k in ['condition_id','property_level','feature_level','region_count','global_tier'])
def group(k):return k[:3]+(k[4],)
def live():
 r=json.loads((P/'batch_report.json').read_text());return r,{cell(x['request']) for x in r['missing']},{tuple(x['group']):x['answer_shortfalls'] for x in r['distributions']}
def active(request,category):
 _,missing,short=live();k=cell(request);return k in missing and short.get(group(k),{}).get(category,0)>0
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
 jobs=[];skipped=collections.Counter()
 for m in r['missing']:
  request=m['request'];k=cell(request);c,p,f,n,tier=k
  if json.dumps(k,separators=(',',':')) in proofs:continue
  if c=='C-099':
   if p not in (2,4,6) or f not in (2,4,7) or n<int(f)+4+int(p)-2:continue
  elif c=='C-057':
   if (p,f,tier) not in ((2,2,'simple'),(2,7,'complex'),(7,4,'simple')):continue
   if n<(int(p)+3 if f==2 else int(p)+8+5 if tier=='complex' else int(p)+5):continue
  else:continue
  for category,count in short.get(group(k),{}).items():
   if category not in (('0','1','2') if c=='C-099' else ('"none"',)):continue
   if (k,category) in available:skipped['already_has_unused_pair_compatible_candidate']+=1;continue
   jobs.append(dict(request=dict(request,_target_category=category),category=category,missing_category_count=count))
 jobs.sort(key=lambda x:(x['request']['global_tier']!='complex',x['request']['property_level']!=2,-x['missing_category_count'],x['request']['region_count'],x['request']['feature_level']))
 out=dict(report_at=r['updated_at'],accepted_snapshot=r['accepted_items'],jobs=jobs,skipped=dict(skipped),policy='Only currently missing exact settings and final answer categories; one valid candidate reserves an exact setting/category until formal selection.')
 (P/'live_targets_v11.json').write_text(json.dumps(out,indent=2));print('Live target jobs',len(jobs),'skipped',dict(skipped))
