"""Plan source-supported native simplification and simple-geometry variants."""
import json,collections,math
from pathlib import Path
P=Path(__file__).resolve().parent/'outputs/full_dataset_Dec12';pool=json.loads((P/'candidate_pool.json').read_text());report=json.loads((P/'batch_report.json').read_text());proof=json.loads((P/'availability_proofs_Dec13.json').read_text());short={tuple(x['group']):x['answer_shortfalls'] for x in report['distributions']};cell=lambda x:tuple(x[k] for k in ['condition_id','property_level','feature_level','region_count','global_tier']);index=collections.defaultdict(list);by_ident={}
for x in pool['items']:index[cell(x)[:4],x['answer_quota_category']].append(x);by_ident[cell(x),x['diagram_signature']]=x
partners={tuple(x['setting']):by_ident.get((tuple(x['setting']),x['diagram_signature'])) for x in json.loads((P/'accepted_ledger.json').read_text())};jobs=[]
for entry in report['missing']:
 r=entry['request'];c,p,f,n,t=cell(r)
 if t!='simple' or json.dumps(cell(r),separators=(',',':')) in proof:continue
 other=partners.get((c,p,f,n,'complex'));upper=math.floor(2.5*n+1)-math.ceil(.75*n)
 if other:upper=min(upper,other['interior_vertex_count']-math.ceil(.75*n))
 for category,demand in (short.get((c,p,f,t),{}) or {None:1}).items():
  xs=index[(c,p,f,n),category]
  for module in ['constructive_native_straighten_v63_Dec14','constructive_native_simple_variant_v64_Dec14']:
   candidates=[x for x in xs if (x['interior_vertex_count']>upper if 'straighten' in module else x['interior_vertex_count']+3<=upper)]
   candidates.sort(key=lambda x:x['interior_vertex_count'])
   seen=set()
   for x in candidates:
    if x['diagram_signature'] in seen:continue
    seen.add(x['diagram_signature'])
    target=dict(r,_target_category=category,_recipe_module=module,_source_graph=str(P/x['graph_path']),_source_item_id=x['item_id'],_source_inputs=x['question_inputs'],_source_evidence=x.get('evidence',{}),_reroute_source_signature=x['diagram_signature'],_simple_max_iv=upper)
    jobs.append(dict(request=target,source_IV=x['interior_vertex_count'],category_shortfall=demand))
    if len(seen)>=2:break
by=collections.defaultdict(list)
for x in sorted(jobs,key=lambda x:(abs(x['request']['region_count']-14),x['source_IV'])):by[(x['request']['condition_id'],x['request']['_recipe_module'])].append(x)
selected=[]
for _,rows in sorted(by.items(),key=lambda z:-len(z[1])):selected.append(rows[0])
(P/'simple_source_targets_v64.json').write_text(json.dumps(dict(accepted_snapshot=report['accepted_items'],prototype_jobs=selected,all_source_jobs=jobs),indent=2));print('SIMPLE source jobs',len(jobs),'prototype jobs',len(selected))
