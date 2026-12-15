"""Native interior triangle with radial outer partitions and three clear extension lines."""
from pathlib import Path
from unittest.mock import patch
import json,math,numpy as np
import Graph,Split,BuildRandomMap as B,FinalizeFaces
from taxonomy_geometry_20261112 import MapView,xy
from constructive_HK_contact_examples_Nov27 import face_at
from constructive_native_straighten_v63_Dec14 import merge_cleanup
from native_collinear_cleanup_v73_Dec14 import collapse_collinear
from trial_native_transactions_Dec11 import transactions,snapshot,restore,guarded
from contact_background_proposals_Dec11 import split_background
from line_crossing_quality import assess_crossed_regions
from existing_map_padding_v103_Dec14 import pad_existing

def make_map(seed,n,tier,request,variant=0):
 if request['condition_id']!='C-036' or request['property_level']!=3 or n<5:raise ValueError('three_extension_profile_required')
 rng=np.random.default_rng(seed);theta=float(rng.uniform(0,2*math.pi));center=np.array([.5,.5])+rng.uniform(-.025,.025,2);angles=np.arange(3)*2*math.pi/3+theta+rng.uniform(-.06,.06,3);points=[center+float(rng.uniform(.26,.30))*np.array([math.cos(a),math.sin(a)]) for a in angles];probe=np.mean(points,axis=0);order=list(range(3));rng.shuffle(order);step=0
 def add(*args,**kwargs):
  nonlocal step
  j=order[step];pa,pb=points[j],points[(j+1)%3];d=pb-pa;face=face_at(*probe);hits=[]
  for e in face.edges:
   a=np.array([e.tail.p.x,e.tail.p.y]);v=np.array([e.head.p.x-e.tail.p.x,e.head.p.y-e.tail.p.y]);den=v[0]*d[1]-v[1]*d[0]
   if abs(den)<1e-10:continue
   t=((pa[0]-a[0])*d[1]-(pa[1]-a[1])*d[0])/den
   if 1e-7<t<1-1e-7:q=a+t*v;hits.append((float(np.dot(q,d)),e,Graph.Vector(*q)))
  hits.sort(key=lambda z:z[0])
  if len(hits)!=2 or not Split.SplitFaceEE(face,hits[0][1],hits[0][2],hits[1][1],hits[1][2]):raise ValueError('three_extension_support_cut_failed')
  B.generation_trace.append(dict(split_type='EE',sampling_policy='native three-extension triangle core'));step+=1
 with transactions(),patch.object(B,'AddRandomFace',add):m=B.BuildRandomMap(4,1,1,seed)
 target=face_at(*probe);corners=list(dict.fromkeys(target.vertices));protected={v.num for v in corners}
 with transactions():
  for corner in corners:
   rays=[e for e in corner.outarcs if e.leftFace.bounded and e.reverse.leftFace.bounded and e.leftFace is not target and e.reverse.leftFace is not target]
   if len(rays)!=1:raise ValueError('triangle_outer_ray_not_unique')
   ray=rays[0];saved=snapshot();merged=merge_cleanup(ray.leftFace,ray.reverse.leftFace);collapse_collinear(protected);after=snapshot();success=False
   base=math.atan2(corner.p.y-probe[1],corner.p.x-probe[0])
   for shift in (0,.12,-.12,.24,-.24):
    restore(after);dx,dy=math.cos(base+shift),math.sin(base+shift);hits=[]
    for e in merged.edges:
     if corner in (e.tail,e.head):continue
     a=e.tail.p;ex,ey=e.head.p.x-a.x,e.head.p.y-a.y;den=ex*dy-ey*dx
     if abs(den)<1e-10:continue
     t=((corner.p.x-a.x)*dy-(corner.p.y-a.y)*dx)/den
     if .01<t<.99:
      q=Graph.Vector(a.x+t*ex,a.y+t*ey);distance=(q.x-corner.p.x)*dx+(q.y-corner.p.y)*dy
      if distance>1e-8:hits.append((distance,e,q))
    if not hits:continue
    _,edge,q=min(hits,key=lambda z:z[0])
    if Split.SplitFaceVE(merged,corner,edge,q):success=True;break
   if not success:restore(saved);raise ValueError('native_radial_outer_ray_failed')
   B.generation_trace.append(dict(split_type='native_outer_union_then_VE',sampling_policy='remove supporting-line overlaps outside the triangle'))
  FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
  edges=[[e.tail.num,e.head.num] for e in target.edges];coords={v.num:xy(v) for v in Split.vertices};lines=[(coords[a],coords[b]) for a,b in edges]
  def acceptable():
   FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces);mm=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1));V=MapView(mm)
   if target not in V.fs or len(V.edges[target])!=3 or any(len(e['meets'])!=1 for e in V.edges[target]):return False
   counts=[]
   for a,b in lines:
    seq,_=V.line(a,b);counts.append(len(seq))
    if len(seq)!=len(set(seq)) or not assess_crossed_regions({g.letter:V.points[g] for g in seq},a,b,1)['acceptable']:return False
   return max(counts)-min(counts)<=1 and 2<=min(counts)<=4 and max(counts)<=5
  if not acceptable():raise ValueError('triangle_extension_workload_unclear')
  while len([f for f in Split.faces if f.bounded])<n:
   success=False;fs=sorted([f for f in Split.faces if f.bounded and f is not target],key=lambda f:-f.area)
   for attempt in range(90):
    face=fs[attempt%min(7,len(fs))];saved=snapshot()
    if guarded(lambda face,path=False:split_background(face,path=False),face,False) and acceptable():success=True;break
    restore(saved)
   if not success:raise ValueError('three_extension_outer_padding_failed')
   B.generation_trace.append(dict(split_type='EE',sampling_policy='native outer split preserving three source edges and comparable line workloads'))
 m=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1));m.generation_trace=list(B.generation_trace);m.source_inputs={'edges':edges}
 if tier=='simple':return m
 import generate_full_dataset_Dec12 as G
 from certify_native_task_proposal_v95_Dec14 import certify
 from constructive_native_retessellate_v107_Dec14 import make_map as enrich
 if not certify(m,seed,request):raise ValueError('three_extension_core_task_not_found')
 x=m.certified_task_proposals[0];folder=G.OUT/'native_cores';folder.mkdir(exist_ok=True);path=folder/(str(seed)+'_three_extensions.json');path.write_text(json.dumps(G.graph_of(m)))
 rr=dict(request,_source_graph=str(path),_source_item_id='native_three_extensions_'+str(seed),_source_inputs=x['question_inputs'],_source_evidence=x.get('evidence',{}))
 return enrich(seed+53,n,tier,rr,variant)
