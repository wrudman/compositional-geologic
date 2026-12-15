"""New fixed-N geometry through native split and simple-boundary union operations.
All new paths pass the original native split checks; final task/global checks remain upstream.
"""
from pathlib import Path
import json,math,numpy as np
import Graph,Split,BuildRandomMap as B,FinalizeFaces,GraphCheck
from load_native_graph_Dec04 import load
from trial_native_transactions_Dec11 import transactions,snapshot,restore,validate_active

TOPOLOGICAL={'C-003','C-009','C-012','C-055','C-057','C-060','C-097','C-098','C-099','C-100','C-101','C-102','C-120','C-123'}
def merge_cleanup(a,b):
 selected={a,b};boundary=[e for f in selected for e in f.edges if e.reverse.leftFace not in selected];outgoing={e.tail:e for e in boundary}
 if not boundary or len(outgoing)!=len(boundary):raise ValueError('straighten_union_pinched')
 ordered=[];e=boundary[0]
 while e not in ordered:
  ordered.append(e);e=outgoing.get(e.head)
  if e is None:raise ValueError('straighten_union_open')
 if e is not ordered[0] or len(ordered)!=len(boundary):raise ValueError('straighten_union_has_hole')
 merged=Graph.Face(ordered,True);merged._origin_label=getattr(b,'_origin_label',b.letter)
 if merged.area<.008-1e-9:raise ValueError('straighten_union_area')
 Split.faces[:]=[f for f in Split.faces if f not in selected]+[merged]
 used={v for f in Split.faces for v in f.vertices};Split.vertices[:]=[v for v in Split.vertices if v in used]
 if not validate_active():raise ValueError('straighten_native_graph_check')
 return merged

def collapse_collinear(protected):
 for _ in range(100):
  candidate=None
  for v in Split.vertices:
   if v.num in protected or not (1e-8<v.p.x<1-1e-8 and 1e-8<v.p.y<1-1e-8) or len(v.outarcs)!=2:continue
   a,b=[e.head for e in v.outarcs];dx,dy=a.p.x-v.p.x,a.p.y-v.p.y;ex,ey=b.p.x-v.p.x,b.p.y-v.p.y
   if abs(dx*ey-dy*ex)<1e-9 and dx*ex+dy*ey<0:candidate=(v,a,b);break
  if candidate is None:return
  v,a,b=candidate;edge=Graph.Edge(a,b,True)
  for face in list(v.faces):
   incoming=next(i for i,e in enumerate(face.edges) if e.head is v);rotated=face.edges[incoming:]+face.edges[:incoming];forward=edge if rotated[0].tail is a else edge.reverse;face.edges=[forward]+rotated[2:];face.vertices=Graph.getVertices(face.edges);face.area=Graph.computeArea(face);face.convex=Graph.computeConvex(face);face.box=Graph.BoundingBox(face)
  Split.vertices.remove(v)
  if not validate_active():raise ValueError('collinear_cleanup_native_graph_check')

def make_map(seed,n,tier,request,variant=0):
 if tier!='simple':raise ValueError('straightening_requires_simple')
 np.random.seed(seed);rng=np.random.default_rng(seed);graph=json.loads(Path(request['_source_graph']).read_text());m=load(graph);Split.vertices,Split.edges,Split.faces=m.vertices,m.edges,m.faces;Graph.vertexNum=max(v.num for v in m.vertices)+1;Graph.faceNum=max(f.num for f in m.faces)+1
 if len([f for f in m.faces if f.bounded])!=n:raise ValueError('reroute_source_N_mismatch')
 B.generation_trace=list(graph.get('generation_trace',[]));B.generation_trace.append(dict(split_type='source_native_graph',source_graph=request['_source_graph'],source_item=request.get('_source_item_id')))
 for f in Split.faces:f._origin_label=f.letter
 inputs=request['_source_inputs'];evidence=request.get('_source_evidence',{});cid=request['condition_id'];protected_vertices=set();labels=set()
 def visit(value,key=''):
  if isinstance(value,dict):
   for k,v in value.items():visit(v,k)
  elif isinstance(value,(list,tuple)):
   for v in value:visit(v,key)
  elif isinstance(value,int) and ('edge' in key or 'vert' in key):protected_vertices.add(value)
  elif isinstance(value,str) and any(f.letter==value for f in Split.faces if f.bounded):labels.add(value)
 visit(inputs)
 if cid=='C-113':labels.update(evidence.get('edge_counts',{}))
 protected_faces={f for f in Split.faces if f.letter in labels} if cid not in TOPOLOGICAL else set()
 source_segments=[];points_by_id={v.num:v.p for v in Split.vertices}
 def edge_hints(value,key=''):
  if isinstance(value,dict):
   for k,v in value.items():edge_hints(v,k)
  elif isinstance(value,(list,tuple)):
   if 'edge' in key and len(value)==2 and all(isinstance(v,int) and v in points_by_id for v in value):source_segments.append(tuple(points_by_id[v] for v in value))
   else:
    for v in value:edge_hints(v,key)
 edge_hints(inputs)
 def on_source(e):
  for a,b in source_segments:
   dx,dy=b.x-a.x,b.y-a.y;d2=dx*dx+dy*dy
   if all(abs(dx*(v.p.y-a.y)-dy*(v.p.x-a.x))<1e-9 and -1e-9<=(v.p.x-a.x)*dx+(v.p.y-a.y)*dy<=d2+1e-9 for v in (e.tail,e.head)):return True
  return False
 upper=int(request.get('_simple_max_iv',math.floor(2.5*n+1)-math.ceil(.75*n)));iv=lambda:sum(1e-8<v.p.x<1-1e-8 and 1e-8<v.p.y<1-1e-8 for v in Split.vertices);changed=False
 with transactions():
  for iteration in range(35):
   options=[]
   for face in Split.faces:
    if not face.bounded or face in protected_faces:continue
    edges=face.edges;count=len(edges)
    for start in range(count):
     for middle_count in range(min(7,count-2),0,-1):
      chain=[edges[(start+j)%count] for j in range(middle_count+1)];va,vb=chain[0].tail,chain[-1].head;mids=[e.head for e in chain[:-1]];neighbor=chain[0].reverse.leftFace
      if not neighbor.bounded or neighbor in protected_faces or any(e.reverse.leftFace is not neighbor or on_source(e) for e in chain):continue
      if va.num in protected_vertices or vb.num in protected_vertices or any(v.num in protected_vertices or len(v.outarcs)!=2 or not (1e-8<v.p.x<1-1e-8 and 1e-8<v.p.y<1-1e-8) for v in mids):continue
      ps=[va.p]+[v.p for v in mids]+[vb.p];area=abs(sum(a.x*b.y-b.x*a.y for a,b in zip(ps,ps[1:]+ps[:1])))/2
      if area<.008-1e-9:continue
      options.append((middle_count+area,face,neighbor,va,vb,mids))
   options.sort(key=lambda x:-x[0]);success=False
   for _,owner,neighbor,va,vb,mids in options[:80]:
    saved=snapshot();before_faces=set(Split.faces);old_iv=iv()
    try:
     if not Split.SplitFaceVV(owner,va,vb):restore(saved);continue
     newfaces=set(Split.faces)-before_faces;sliver=next(f for f in newfaces if all(v in f.vertices for v in mids))
     for kept in newfaces-{sliver}:kept._origin_label=getattr(owner,'_origin_label',owner.letter)
     merge_cleanup(sliver,neighbor);collapse_collinear(protected_vertices);FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
     if not GraphCheck.GraphCheck(Split.vertices,Split.edges,Split.faces) or len([f for f in Split.faces if f.bounded])!=n or iv()>=old_iv:raise ValueError('straighten_final_native_check')
     B.generation_trace.append(dict(split_type='native_VV_then_union',sampling_policy='fixed-N native boundary straightening',old_endpoints=[va.num,vb.num],removed_bends=old_iv-iv()));success=True;changed=True;break
    except (ValueError,AssertionError,IndexError,AttributeError,StopIteration,ZeroDivisionError):restore(saved)
   if not success:break
  if not changed or iv()>upper:raise ValueError('native_straightening_target_not_reached')
 result=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1));result.generation_trace=list(B.generation_trace);result.source_face_origins={f._origin_label:f for f in Split.faces if f.bounded};result.source_inputs=inputs;return result
