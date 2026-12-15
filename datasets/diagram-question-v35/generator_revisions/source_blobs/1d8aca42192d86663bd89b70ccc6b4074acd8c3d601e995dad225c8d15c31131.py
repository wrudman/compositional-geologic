"""Preserve adopted selection rules while enforcing physical geometry uniqueness."""
from pathlib import Path
import json,copy
from selection_joint_Dec13 import select as optimize,cell
from physical_geometry_signature_Dec14 import signature

def select(items,requests,root,seed,**kwargs):
 root=Path(root);cachepath=root/'physical_signature_cache_Dec14.json';cache=json.loads(cachepath.read_text()) if cachepath.exists() else {};work=[];originals={}
 for x in items:
  key=x['graph_path']
  if key not in cache:cache[key]=signature(json.loads((root/key).read_text()))
  y=dict(x,diagram_signature=cache[key]);work.append(y);originals[x['item_id']]=x
 tmp=cachepath.with_suffix('.tmp');tmp.write_text(json.dumps(cache));tmp.replace(cachepath)
 chosen,report=optimize(work,requests,root,seed,**kwargs)
 if (root/'dataset.json').exists() and (root/'batch_report.json').exists():
  previous=json.loads((root/'batch_report.json').read_text());data=json.loads((root/'dataset.json').read_text())
  if not previous.get('validation',{}).get('issues') and previous.get('accepted_items',0)>len(chosen):
   lookup={(cell(x),x['diagram_signature'],x['answer_quota_category']):x for x in items};restored=[lookup.get((cell(x),x['diagram_signature'],x['answer_quota_category'])) for x in data['items']]
   if all(restored) and len({cache[x['graph_path']] for x in restored})==len(restored):
    report=copy.deepcopy(previous);report['solver']=dict(retained_physically_unique_incumbent=True,attempt_accepted=len(chosen),attempt=report['solver']);chosen=[dict(x,diagram_signature=cache[x['graph_path']]) for x in restored]
 result=[]
 for y in chosen:
  x=dict(originals[y['item_id']]);x['physical_geometry_signature']=y['diagram_signature'];result.append(x)
 report['physical_unique_geometries']=len({x['physical_geometry_signature'] for x in result});assert report['physical_unique_geometries']==len(result)
 return result,report
