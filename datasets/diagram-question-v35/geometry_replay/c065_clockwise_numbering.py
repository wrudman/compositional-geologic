"""Number selected angles clockwise, with a freely sampled first angle."""
import re,copy
POLICY='Number selected angles clockwise around their common owner region; first selected angle varies independently of angle size. This helps locating angles without disclosing size order.'
def order(boundary,points,selected):
 signed=sum(points[a][0]*points[b][1]-points[b][0]*points[a][1] for a,b in zip(boundary,boundary[1:]+boundary[:1]));indices={v:i for i,v in enumerate(boundary)};start=indices[selected[0]];direction=-1 if signed>0 else 1
 return sorted(range(len(selected)),key=lambda i:((indices[selected[i]]-start)*direction)%len(boundary))
def adapt_item(item,graph,consecutive=False):
 x=copy.deepcopy(item);angles=x['question_inputs']['angles'];owners={a['region'] for a in angles};assert len(owners)==1;owner=next(iter(owners));r=next(r for r in graph['regions'] if r['label']==owner);points={v['id']:(v['x'],v['y']) for v in graph['vertices']};perm=order(r['vertex_ids'],points,[a['vertex_id'] for a in angles])
 if consecutive:
  boundary=r['corner_vertex_ids'];signed=sum(points[a][0]*points[b][1]-points[b][0]*points[a][1] for a,b in zip(boundary,boundary[1:]+boundary[:1]));direction=-1 if signed>0 else 1;indices={v:i for i,v in enumerate(boundary)}
  for start in range(len(perm)):
   trial=perm[start:]+perm[:start]
   if all((indices[angles[b]['vertex_id']]-indices[angles[a]['vertex_id']])*direction%len(boundary)==1 for a,b in zip(trial,trial[1:])):perm=trial;break
  else:raise ValueError('Selected angles are not consecutive genuine corners')
 mapping={old+1:new+1 for new,old in enumerate(perm)}
 def rename(v):
  if isinstance(v,str):return re.sub(r'\ba(\d+)\b',lambda m:'a'+str(mapping.get(int(m[1]),int(m[1]))),v)
  if isinstance(v,list):return [rename(z) for z in v]
  if isinstance(v,dict):return {k:rename(z) for k,z in v.items()}
  return v
 defs=re.findall(r'Let a\d+ be .*?\.(?= Let a\d+ be | Order)',x['question']);assert len(defs)==len(angles)
 tail=x['question'][x['question'].index(' Order'):];x['question']=' '.join(rename(defs[i]) for i in perm)+tail;x['answer']=rename(x['answer']);x['question_inputs']['angles']=[angles[i] for i in perm]
 for k in ['angles_degrees','angle_location_records']:
  if k in x['evidence'] and len(x['evidence'][k])==len(perm):x['evidence'][k]=[x['evidence'][k][i] for i in perm]
 x['evidence']=rename(x['evidence']);x['evidence']['numbering_direction']='Clockwise';x['checks']=list(dict.fromkeys(x['checks']+[POLICY]));return x
