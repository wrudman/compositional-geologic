"""Plan adjacent-N native source constructions against real final pair requirements."""
from pathlib import Path
import json,collections,math
P=Path(__file__).resolve().parent/'outputs/full_dataset_Dec12';r=json.loads((P/'batch_report.json').read_text());state=json.loads((P/'candidate_pool.json').read_text());proof=json.loads((P/'availability_proofs_Dec13.json').read_text());cell=lambda x:tuple(x[k] for k in ['condition_id','property_level','feature_level','region_count','global_tier']);index=collections.defaultdict(list);by={}
for x in state['items']:index[cell(x)[:4],x['answer_quota_category']].append(x);by[cell(x),x['diagram_signature']]=x
partners={tuple(x['setting']):by.get((tuple(x['setting']),x['diagram_signature'])) for x in json.loads((P/'accepted_ledger.json').read_text())};short={tuple(x['group']):x['answer_shortfalls'] for x in r['distributions']};jobs=[]
for entry in r['missing']:
 a=entry['request'];c,p,f,n,t=cell(a)
 if json.dumps(cell(a),separators=(',',':')) in proof:continue
 upper=math.floor(2.5*n+1)-math.ceil(.75*n);lower=math.ceil(2.5*n-1-1e-9);other=partners.get((c,p,f,n,'simple' if t=='complex' else 'complex'))
 if other:
  if t=='complex':lower=max(lower,other['interior_vertex_count']+math.ceil(.75*n))
  else:upper=min(upper,other['interior_vertex_count']-math.ceil(.75*n))
 for category,demand in (short.get((c,p,f,t),{}) or {None:1}).items():
  for delta,module in [(-1,'constructive_native_grow_v80_Dec14'),(1,'constructive_native_coarsen_v81_Dec14')]:
   sn=n+delta
   if not 5<=sn<=20:continue
   xs=[x for x in index[(c,p,f,sn),category] if (x['global_tier']=='complex' if t=='complex' else x['global_tier']=='simple')]
   xs.sort(key=lambda x:(abs(x['interior_vertex_count']-((lower+2.5*delta) if t=='complex' else 0))))
   seen=set()
   for x in xs:
    if x['diagram_signature'] in seen:continue
    seen.add(x['diagram_signature']);target=dict(a,_target_category=category,_recipe_module=module,_source_graph=str(P/x['graph_path']),_source_item_id=x['item_id'],_source_inputs=x['question_inputs'],_source_evidence=x.get('evidence',{}),_reroute_source_signature=x['diagram_signature'],_source_N=sn,_simple_max_iv=upper,_complex_min_iv=lower)
    jobs.append(dict(request=target,source_IV=x['interior_vertex_count'],category_shortfall=demand))
    if len(seen)>=3:break
bytype=collections.defaultdict(list)
for x in sorted(jobs,key=lambda x:(abs(x['request']['region_count']-14),-x['category_shortfall'])):
 a=x['request'];bytype[(a['condition_id'],a['global_tier'],a['_recipe_module'])].append(x)
selected=[];seen_type=set()
for key,rows in sorted(bytype.items(),key=lambda z:-len(z[1])):
 c,t,module=key
 if (c,t) in seen_type:continue
 seen_type.add((c,t));selected.append(rows[0])
 if len(selected)>=85:break
(P/'adjacent_targets_v82.json').write_text(json.dumps(dict(accepted_snapshot=r['accepted_items'],prototype_jobs=selected,all_source_jobs=jobs),indent=2));print('ADJACENT source jobs',len(jobs),'prototype jobs',len(selected),'types',len({x['request']['condition_id'] for x in selected}))
