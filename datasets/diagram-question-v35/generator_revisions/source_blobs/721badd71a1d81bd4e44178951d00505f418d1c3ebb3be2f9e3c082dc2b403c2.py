"""Find actual source geometry for missing fixed-N complex task/category cells."""
from pathlib import Path
import json,collections,math
P=Path(__file__).resolve().parent/'outputs/full_dataset_Dec12';ROOT=P.parent.parent
cell=lambda x:tuple(x[k] for k in ['condition_id','property_level','feature_level','region_count','global_tier'])
r=json.loads((P/'batch_report.json').read_text());state=json.loads((P/'candidate_pool.json').read_text());proof=json.loads((P/'availability_proofs_Dec13.json').read_text());short={tuple(x['group']):x['answer_shortfalls'] for x in r['distributions']};index=collections.defaultdict(list)
for x in state['items']:index[cell(x)[:4],x['answer_quota_category']].append(x)
jobs=[]
for m in r['missing']:
 a=m['request'];c,p,f,n,t=cell(a)
 if t!='complex' or json.dumps(cell(a),separators=(',',':')) in proof:continue
 categories=short.get((c,p,f,t),{}) or {None:1}
 for category,count in categories.items():
  sources=[x for x in index[(c,p,f,n),category] if x['interior_vertex_count']<math.ceil(2.5*n-1-1e-9)]
  if not sources:continue
  sources.sort(key=lambda x:-x['interior_vertex_count']);seen=set();choices=[]
  for x in sources:
   if x['diagram_signature'] in seen:continue
   seen.add(x['diagram_signature']);choices.append(x)
   if len(choices)>=3:break
  for x in choices:
   target=dict(a,_target_category=category,_recipe_module='constructive_native_reroute_v60_Dec14',_source_graph=str(P/x['graph_path']),_source_item_id=x['item_id'],_source_inputs=x['question_inputs'],_source_evidence=x.get('evidence',{}))
   jobs.append(dict(request=target,source_IV=x['interior_vertex_count'],category_shortfall=count))
# Test two different task/local/category groups per type before enabling expansion.
by=collections.defaultdict(list)
for x in sorted(jobs,key=lambda x:(abs(x['request']['region_count']-14),-x['source_IV'])):by[x['request']['condition_id']].append(x)
selected=[]
for c,rows in sorted(by.items(),key=lambda z:-len(z[1])):
 seen=set()
 for x in rows:
  a=x['request'];k=(a['property_level'],a['feature_level'],a['_target_category'])
  if k in seen:continue
  seen.add(k);selected.append(x)
  if len(seen)>=2:break
out=dict(accepted_snapshot=r['accepted_items'],source_supported_jobs=len(jobs),prototype_jobs=selected,all_source_jobs=jobs)
(P/'reroute_targets_v60.json').write_text(json.dumps(out,indent=2));print('REROUTE prototype jobs',len(selected),'source-supported recipes',len(jobs),'types',len(by))
