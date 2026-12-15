"""Distinct original edges joining on a union boundary."""
import math
from collections import Counter
POLICY='Specify distinct geometric edges. Yes requires one contiguous straight chain on the final union boundary. Prefer Yes chains away from the frame and No chains with exactly one 5–30 degree bend, all other joins straight. At any shared endpoint, nonstraight deviations below 5 degrees are excluded. Keep Yes/No balance and workload bounds.'
def assess(edges,points,on_boundary,bounds):
 def cross(a,b):return a[0]*b[1]-a[1]*b[0]
 def sub(a,b):return(a[0]-b[0],a[1]-b[1])
 segments=[(points[a],points[b]) for a,b in edges];keys=[tuple(sorted((a,b))) for a,b in segments]
 distinct=len(keys)==len(set(keys))
 for i,(a,b) in enumerate(segments):
  axis=0 if abs(a[0]-b[0])>=abs(a[1]-b[1]) else 1
  for c,d in segments[:i]:
   if abs(cross(sub(b,a),sub(c,a)))<1e-8 and abs(cross(sub(b,a),sub(d,a)))<1e-8:
    overlap=min(max(a[axis],b[axis]),max(c[axis],d[axis]))-max(min(a[axis],b[axis]),min(c[axis],d[axis]))
    if overlap>1e-8:distinct=False
 a,b=segments[0];d=sub(b,a)
 collinear=all(abs(cross(d,sub(p,a)))<1e-8 for seg in segments for p in seg)
 degree=Counter(p for seg in segments for p in seg);seen={segments[0][0]}
 for _ in segments:
  for a,b in segments:
   if a in seen or b in seen:seen.update((a,b))
 chain=distinct and len(seen)==len(degree) and sum(n==1 for n in degree.values())==2 and all(n<=2 for n in degree.values())
 deviations=[]
 for i,(a,b) in enumerate(segments):
  for c,d in segments[:i]:
   shared=set((a,b))&set((c,d))
   if len(shared)!=1:continue
   p=next(iter(shared));u=sub(b if a==p else a,p);v=sub(d if c==p else c,p)
   interior=math.degrees(math.atan2(abs(cross(u,v)),sum(x*y for x,y in zip(u,v))));deviations.append(abs(180-interior))
 readable=all(t<1e-6 or t>=5-1e-8 for t in deviations)
 frame_count=sum(any(abs(a[axis]-side)<1e-8 and abs(b[axis]-side)<1e-8 for axis,limit in enumerate(bounds) for side in (0,limit)) for a,b in segments)
 failures=sum(not x for x in (collinear,on_boundary,chain))
 bends=[t for t in deviations if t>1e-6]
 majority_collinear=any(all(abs(cross(sub(segments[j][1],segments[j][0]),sub(p,segments[j][0])))<1e-8 for i,seg in enumerate(segments) if i!=omitted for p in seg) for omitted in range(len(segments)) for j in range(len(segments)) if j!=omitted)
 near_miss=majority_collinear and chain and on_boundary and not collinear and len(bends)==1 and 5-1e-8<=bends[0]<=30+1e-8
 return {'near_miss_no':near_miss,'distinct_edges':distinct,'collinear':collinear,'on_union_boundary':on_boundary,'end_to_end':chain,'shared_endpoint_turn_degrees':deviations,'chain_readable':readable,'reference_frame_edge_count':frame_count,'failed_condition_count':failures,'single_condition_no':failures==1}

LAYOUT_POLICY='Prefer varied constituent shapes and branch directions. Downweight layouts where at least four constituents are almost all quadrilaterals with parallel longest sides; retain a minority for diversity. This is a soft sampling preference, independent of Yes/No quotas and all geometric filters.'
def assess_layout(polygons):
 axes=[];quads=0
 for poly in polygons:
  quads+=len(poly)==4
  sides=[(b[0]-a[0],b[1]-a[1]) for a,b in zip(poly,poly[1:]+poly[:1])]
  v=max(sides,key=lambda v:v[0]**2+v[1]**2);n=math.hypot(*v);axes.append((v[0]/n,v[1]/n))
 parallel=max(sum(abs(a[0]*b[0]+a[1]*b[1])>=.985 for b in axes) for a in axes)
 strip_like=len(polygons)>=4 and quads/len(polygons)>=.8 and parallel/len(polygons)>=.8
 return {'strip_like_layout':strip_like,'layout_diversity_preferred':not strip_like}
