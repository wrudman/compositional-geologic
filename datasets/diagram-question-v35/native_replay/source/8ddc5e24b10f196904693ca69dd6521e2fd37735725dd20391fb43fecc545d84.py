"""Applicable review filters for C-113 onward; mathematical bounds unchanged."""
import math
from line_crossing_quality import assess_extra_contacts,assess_crossed_regions
IDS={'C-113','C-114','C-115','C-116','C-118','C-119','C-120','C-121','C-122','C-123'}
def assess(cid,inp,ev,points,regions,bounds):
 if cid not in IDS:return {'acceptable':True,'checks':[]}
 checks=[];fail=[];details={}
 def check(ok,text):
  checks.append(text)
  if not ok:fail.append(text)
 def edges(vs):return list(zip(vs,vs[1:]+vs[:1]))
 def cross(a,b):return a[0]*b[1]-a[1]*b[0]
 def delta(a,b):return (a[0]-b[0],a[1]-b[1])
 def corner_ids(vs):
  return [v for i,v in enumerate(vs) if abs(cross(delta(points[v],points[vs[i-1]]),delta(points[vs[(i+1)%len(vs)]],points[v])))>1e-9]
 def clear(vs):
  cv=corner_ids(vs);ts=[]
  for i,v in enumerate(cv):
   a=delta(points[v],points[cv[i-1]]);b=delta(points[cv[(i+1)%len(cv)]],points[v]);ts.append(math.degrees(math.atan2(abs(cross(a,b)),sum(x*y for x,y in zip(a,b)))))
  return all(t>=15-1e-7 for t in ts)
 targets=[]
 if cid=='C-113':targets=list(ev['edge_counts'])
 elif cid in {'C-114','C-116','C-123'}:targets=inp['regions']
 elif cid in {'C-118','C-119','C-120','C-121'}:targets=[inp['target_region']]
 if targets:check(all(clear(regions[f]) for f in targets),'All counted boundary turns of the task regions must deviate at least 15 degrees from straight continuation.')
 if cid in {'C-115','C-122'}:
  es=[e for f in inp['source_regions'] for e in edges(regions[f])];boundary=[(a,b) for a,b in es if (b,a) not in es];nxt=dict(boundary);vs=[boundary[0][0]]
  while nxt[vs[-1]]!=vs[0]:
   vs.append(nxt[vs[-1]])
   if len(vs)>len(boundary):return {'acceptable':False,'checks':checks,'failures':['Invalid union cycle']}
  check(clear(vs),'All counted turns on the union boundary must deviate at least 15 degrees from straight continuation.')
 if cid in {'C-113','C-120'}:
  a,b=[points[v] for v in inp['source_edge']];d=delta(b,a);den=sum(t*t for t in d)
  check(all(0<t<bound for v in inp['source_edge'] for t,bound in zip(points[v],bounds)),'Both source-edge endpoints must lie inside the frame so both extensions continue within the diagram.')
  contacts=assess_extra_contacts(points,[e for vs in regions.values() for e in edges(vs)],inp['source_edge'])
  check(contacts['acceptable'],'Beyond the source segment, the extensions must not overlap other boundaries or pass exactly through another vertex.')
  polygons={f:[points[v] for v in vs] for f,vs in regions.items()};records={}
  # Split the supporting line at every boundary crossing, then classify interval midpoints.
  ts=[]
  for vs in regions.values():
   for u,v in edges(vs):
    p,q=points[u],points[v];e=delta(q,p);det=cross(d,e)
    if abs(det)<1e-12:continue
    t=cross(delta(p,a),e)/det;s=cross(delta(p,a),d)/det
    if -1e-9<=s<=1+1e-9:ts.append(t)
  ts=sorted(set(round(t,11) for t in ts))
  def inside(p,poly):
   x,y=p;odd=False
   for u,v in zip(poly,poly[1:]+poly[:1]):
    if abs(cross(delta(v,u),delta(p,u)))<1e-9 and min(u[0],v[0])-1e-9<=x<=max(u[0],v[0])+1e-9 and min(u[1],v[1])-1e-9<=y<=max(u[1],v[1])+1e-9:return False
    if (u[1]>y)!=(v[1]>y) and x<(v[0]-u[0])*(y-u[1])/(v[1]-u[1])+u[0]:odd=not odd
   return odd
  before=after=False
  for l,r in zip(ts,ts[1:]):
   if r-l<1e-9:continue
   mid=(l+r)/2;p=(a[0]+mid*d[0],a[1]+mid*d[1])
   if any(inside(p,poly) for poly in polygons.values()):
    before|=mid<0;after|=mid>1
  check(before and after,'Each outward extension must pass through at least one region interior before reaching the frame.')
  crossed={f:poly for f,poly in polygons.items() if any(inside((a[0]+(l+r)/2*d[0],a[1]+(l+r)/2*d[1]),poly) for l,r in zip(ts,ts[1:]) if r-l>1e-9)}
  quality=assess_crossed_regions(crossed,a,b,bounds[0]*bounds[1]);check(quality['acceptable'],'The smaller piece cut from every crossed region must be at least 5% of that region’s area; no whole-diagram area floor.')
 if cid=='C-113':
  values=list(ev['edge_counts'].values());check(max(values)-min(values)<=3,'The largest and smallest crossed-region edge counts must differ by at most three; the maximum remains unique.')
 if cid=='C-116':
  counts=[len(corner_ids(regions[f])) for f in inp['regions']];check(abs(counts[0]-counts[1])<=3,'For No comparisons, the two edge counts must differ by at most three. Balance Yes/No where feasible; odd local totals allow only No.')
 if cid=='C-118':
  from c118_reference_sampling import MAX_MIDPOINT_DISTANCE_RATIO
  ds=sorted(ev['midpoint_distances'].values());check(len(ds)>=2 and ds[0]>1e-9 and 1.2-1e-9<=ds[1]/ds[0]<=MAX_MIDPOINT_DISTANCE_RATIO+1e-9,'The second-nearest/nearest shared-edge midpoint distance ratio must be between 1.2 and 2.0; distances must be positive.')
 if cid=='C-121':
  lengths=sorted(ev['shared_lengths'].values());check(len(lengths)>=2 and lengths[0]>1e-9 and all(b/a>=1.2-1e-9 for a,b in zip(lengths,lengths[1:])),'Adjacent shared-edge lengths in the ranking must have ratio at least 1.2; zero lengths and ties are excluded.')
 if cid=='C-123':checks.append('Balance equal/unequal neighbor-set answers within local × global conditions where feasible; preserve exact set comparison.')
 return {'acceptable':not fail,'checks':checks,'failures':fail}
