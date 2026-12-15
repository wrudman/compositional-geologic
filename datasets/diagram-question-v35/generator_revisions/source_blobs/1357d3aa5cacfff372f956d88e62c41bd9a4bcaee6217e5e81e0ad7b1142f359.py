"""Native independent-angle partitions with a prospective internal-vertex budget."""
import math,numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Graph,Split
from trial_native_transactions_Dec11 import transactions,snapshot,restore,validate_active

def make_map(seed,n,tier='complex',topology='oblique'):
 distributed_hubs=[]
 rng=np.random.default_rng(seed);target=2.5*n;cap=math.floor(2.5*n+1)-math.ceil(.75*n);goals=list(range(math.ceil(target-1),math.floor(target+1)+1));goal=min(goals,key=lambda v:(abs(v-target),float(rng.random()))) if tier=='complex' else int(rng.choice([max(1,round(.6*n)),max(1,round(n)),max(1,round(1.4*n)),cap]))
 def iv():return sum(1e-8<v.p.x<1-1e-8 and 1e-8<v.p.y<1-1e-8 for v in Split.vertices)
 def add(*args,**kwargs):
  current=iv();remaining=n-len([f for f in Split.faces if f.bounded]);last=remaining==1
  for attempt in range(180):
   faces=sorted([f for f in Split.faces if f.bounded],key=lambda f:(-f.area,f.num));preferred=None
   if topology=='frame_junction':
    vertices=[v for v in Split.vertices if (abs(v.p.x)<1e-8 or abs(v.p.x-1)<1e-8 or abs(v.p.y)<1e-8 or abs(v.p.y-1)<1e-8) and not ((abs(v.p.x)<1e-8 or abs(v.p.x-1)<1e-8) and (abs(v.p.y)<1e-8 or abs(v.p.y-1)<1e-8))]
    if vertices:preferred=min(vertices,key=lambda v:(-len(v.outarcs),v.num))
   elif topology=='distributed':
    interior=sorted([v for v in Split.vertices if 1e-8<v.p.x<1-1e-8 and 1e-8<v.p.y<1-1e-8],key=lambda v:v.num)
    for v in interior:
     if len(distributed_hubs)>=2:break
     if v.num not in distributed_hubs and all(math.hypot(v.p.x-w.p.x,v.p.y-w.p.y)>.12 for w in interior if w.num in distributed_hubs):distributed_hubs.append(v.num)
    if distributed_hubs:
     number=distributed_hubs[(n-remaining)%len(distributed_hubs)];preferred=next((v for v in interior if v.num==number),None)
   if preferred is not None and attempt%5!=4:
    incident=[f for f in faces if preferred in f.vertices]
    if incident:faces=incident
   pool=faces[:max(2,min(7,len(faces)))];face=pool[0] if attempt<8 else pool[int(rng.integers(len(pool)))];ps=[v.p for v in face.vertices];xmin,xmax=min(v.x for v in ps),max(v.x for v in ps);ymin,ymax=min(v.y for v in ps),max(v.y for v in ps)
   cx=(xmin+xmax)/2+float(rng.uniform(-.28,.28))*(xmax-xmin);cy=(ymin+ymax)/2+float(rng.uniform(-.28,.28))*(ymax-ymin);angle=float(rng.uniform(0,math.pi));dx,dy=math.cos(angle),math.sin(angle);hits=[]
   for edge in face.edges:
    a,b=edge.tail.p,edge.head.p;ex,ey=b.x-a.x,b.y-a.y;den=ex*dy-ey*dx
    if abs(den)<1e-10:continue
    t=((cx-a.x)*dy-(cy-a.y)*dx)/den
    if .06<t<.94:hits.append(((a.x+t*ex-cx)*dx+(a.y+t*ey-cy)*dy,edge,Graph.Vector(a.x+t*ex,a.y+t*ey)))
   hits.sort(key=lambda h:h[0])
   if len(hits)<2:continue
   candidates=[(a,b) for a,b in zip(hits,hits[1:]) if a[0]<0<b[0]]
   if not candidates:continue
   a,b=candidates[int(rng.integers(len(candidates)))];pa,pb=a[2],b[2];va=None;kind='EE'
   if topology!='oblique' and rng.random()<(.85 if topology in {'frame_junction','distributed'} else .7 if topology=='junction' else .35):
    vertices=[v for v in dict.fromkeys(face.vertices) if (preferred is v) or (topology=='frame_junction' and (abs(v.p.x)<1e-8 or abs(v.p.x-1)<1e-8 or abs(v.p.y)<1e-8 or abs(v.p.y-1)<1e-8)) or (topology!='frame_junction' and 1e-8<v.p.x<1-1e-8 and 1e-8<v.p.y<1-1e-8)]
    if vertices:
     vertices.sort(key=lambda v:(-len(v.outarcs),v.num));va=preferred if preferred in vertices and rng.random()<.9 else vertices[0] if rng.random()<.8 else vertices[int(rng.integers(len(vertices)))];eligible=[e for e in face.edges if e.tail is not va and e.head is not va]
     if eligible:
      edge=eligible[int(rng.integers(len(eligible)))];t=float(rng.uniform(.15,.85));pb=Graph.Vector(edge.tail.p.x+t*(edge.head.p.x-edge.tail.p.x),edge.tail.p.y+t*(edge.head.p.y-edge.tail.p.y));pa=va.p;b=(0,edge,pb);kind='VE'
     else:va=None
   length=math.hypot(pb.x-pa.x,pb.y-pa.y);ends=int(1e-8<pb.x<1-1e-8 and 1e-8<pb.y<1-1e-8)+(int(1e-8<pa.x<1-1e-8 and 1e-8<pa.y<1-1e-8) if va is None else 0)
   if tier=='complex':
    wanted=goal-current-ends if last else round((goal-current)/remaining)-ends
    if not last:wanted+=int(rng.choice([-1,0,0,0,1]))
    bends=max(0,min(6,wanted))
   else:bends=max(0,min(4,round((goal-current)/remaining)-ends))
   if bends and length/(bends+1)<.045:continue
   saved=snapshot()
   try:
    if bends:
     vx,vy=pb.x-pa.x,pb.y-pa.y;amp=min(.10,length*(.12 if bends==1 else .09));nodes=[Graph.Vector(pa.x+vx*t-vy/length*amp*(-1)**j,pa.y+vy*t+vx/length*amp*(-1)**j) for j,t in enumerate(np.linspace(1/(bends+1),bends/(bends+1),bends))];ok=Split.SplitFaceVEPath(face,va,b[1],pb,nodes) if va is not None else Split.SplitFaceEEPath(face,a[1],b[1],pa,pb,nodes)
    else:ok=Split.SplitFaceVE(face,va,b[1],pb) if va is not None else Split.SplitFaceEE(face,a[1],pa,b[1],pb)
    if ok and validate_active():
     actual=iv()
     if tier=='complex' and (actual>math.floor(target+1) or last and abs(actual-target)>1) or tier=='simple' and actual>cap:restore(saved);continue
     B.generation_trace.append(dict(split_type=kind+'Path' if bends else kind,sampling_policy='native adaptive vertex budget; frame or distributed junction proposals',proposed_bends=bends,internal_vertices_before=current,internal_vertices_after=actual,requested_vertex_goal=goal));return
   except (ValueError,AssertionError,IndexError,AttributeError,ZeroDivisionError):pass
   restore(saved)
  raise ValueError('adaptive_vertex_proposal_budget_exhausted')
 with transactions(),patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(n,1,1,seed)
