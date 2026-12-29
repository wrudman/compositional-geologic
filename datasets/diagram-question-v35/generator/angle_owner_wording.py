"""Prefer a clear extremal locator in the angle's own region; keep fallback."""
import re
IDS={'C-006','C-025','C-063','C-065','C-067'}
POLICY='Prefer a unique vertex locator in the region whose interior angle is measured. Own-region cardinal extrema require the existing 3% axis gap. Retain the existing uniquely checked fallback when no clear own-region extremum exists.'
def corners(vs,pts):
 out=[]
 for i,v in enumerate(vs):
  a,b,c=pts[vs[i-1]],pts[v],pts[vs[(i+1)%len(vs)]]
  if abs((b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0]))>1e-9:out.append(v)
 return out
def own_locator(v,owner,points,regions,bounds):
 vs=corners(regions[owner],points)
 if v not in vs:return None
 for axis,high,word in [(0,False,'leftmost'),(0,True,'rightmost'),(1,False,'bottommost'),(1,True,'topmost')]:
  ordered=sorted(vs,key=lambda z:points[z][axis],reverse=high)
  if len(ordered)>1 and ordered[0]==v and abs(points[v][axis]-points[ordered[1]][axis])>=.03*bounds[axis]-1e-9:return f'the {word} vertex of {owner}'
 return None
def rewrite(cid,question,inputs,points,regions,bounds):
 if cid not in IDS:return question,[]
 refs=inputs.get('angles',[])
 if cid=='C-063':
  owner=inputs['target_region'];vs=corners(regions[owner],points);i=vs.index(inputs['reference_vertex_id']);step=-1 if inputs['traversal_direction']=='Clockwise' else 1
  refs=[{'region':owner,'vertex_id':vs[(i+step*j)%len(vs)]} for j in range(len(vs))]
 if cid=='C-006':refs=[{'region':inputs['target_region'],'vertex_id':inputs['vertex_id']}]
 records=[]
 for i,a in enumerate(refs):
  text=own_locator(a['vertex_id'],a['region'],points,regions,bounds)
  if not text:continue
  if cid=='C-006':
   pattern=r'(Let v1 be )([^.]+)(\.)'
  else:pattern=rf'(Let a{i+1} be the interior angle of region {a["region"]} at )([^.]+)(\.)'
  matches=list(re.finditer(pattern,question))
  if len(matches)!=1:continue
  old=matches[0][2];question=re.sub(pattern,lambda m:m[1]+text+m[3],question,count=1)
  records.append({'angle':f'a{i+1}','owner':a['region'],'vertex_id':a['vertex_id'],'previous':old,'description':text,'unique':True})
 return question,records

def shared_region_angle_prompt(question, owner):
    heading, definitions = question.split("\n\n", 1)
    definitions = re.sub(
        rf"Let (a[0-9]+) be the interior angle of region {owner} at ",
        r"\1 is at ", definitions)
    definitions = definitions.replace(" is at its ", " is at the ")
    return f"{heading} All the angles are interior angles of region {owner}.\n\n{definitions}"
