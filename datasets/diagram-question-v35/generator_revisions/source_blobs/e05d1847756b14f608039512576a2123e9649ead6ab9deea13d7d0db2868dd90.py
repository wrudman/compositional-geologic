"""Previously agreed clarity rules applied to remaining review question types."""
import math
from line_crossing_quality import assess_crossed_regions,assess_extra_contacts
RANK_DISTANCE={'C-013','C-027','C-034'}
RANK_LENGTH={'C-037','C-107'}
MAX_LENGTH={'C-104','C-106','C-109'}
IDS=RANK_DISTANCE|RANK_LENGTH|MAX_LENGTH|{'C-108','C-016','C-036','C-042','C-105'}
def assess(cid,inp,ev,points,regions,bounds):
 failures=[];checks=[]
 def require(ok,text):
  checks.append(text)
  if not ok:failures.append(text)
 def ratio(values,only_max=False):
  vs=sorted(values)
  if len(vs)<2 or vs[0]<=1e-9:return False
  pairs=[(vs[-2],vs[-1])] if only_max else list(zip(vs,vs[1:]))
  return all(b/a>=1.2-1e-9 for a,b in pairs)
 if cid in RANK_DISTANCE:
  ds=ev['distances'];rows=ds if cid=='C-034' else [list(ds.values()) if isinstance(ds,dict) else ds]
  require(all(ratio(row) for row in rows),'Compared distances must be positive; consecutive ranked distances must differ by a ratio of at least 1.2.')
 if cid in RANK_LENGTH:require(ratio(ev['lengths']),'Consecutive ranked edge lengths must differ by a ratio of at least 1.2.')
 if cid in MAX_LENGTH:require(ratio(ev.get('candidate_lengths',ev.get('lengths',[])),True),'The longest candidate length must be at least 1.2 times the runner-up; candidate lengths must be positive.')
 if cid=='C-104':
  a,b=[points[v] for v in inp['source_edge']]
  require(not any(abs(a[axis]-side)<1e-9 and abs(b[axis]-side)<1e-9 for axis,bound in enumerate(bounds) for side in (0,bound)),'The reference edge must not lie on the frame, retaining the existing reference-edge filter.')
 if cid=='C-106' and 'reference_edge' not in inp:
  vs=regions[inp['target_region']]
  def det(a,b,c):return (b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0])
  cv=[v for i,v in enumerate(vs) if abs(det(points[vs[i-1]],points[v],points[vs[(i+1)%len(vs)]]))>1e-9]
  lens=[math.dist(points[a],points[b]) for a,b in zip(cv,cv[1:]+cv[:1])]
  require(ratio(lens,True),'The original longest edge used as a locator must also be at least 1.2 times the next-longest original edge.')
 if cid=='C-108':require(ratio([ev['union_longest'],ev['region_longest']]),'The two compared longest-edge lengths must differ by a ratio of at least 1.2.')
 if cid=='C-105':
  vals=ev['edge_lengths'];first=next((i for i,v in enumerate(vals[1:],1) if v>vals[0]+1e-9),None)
  require(all(ratio([vals[0],v]) for v in (vals[1:first+1] if first is not None else vals[1:])),'Each checked edge must differ from the starting edge by a ratio of at least 1.2, including all remaining edges for None.')
 if cid=='C-016':
  xs=sorted(ev['values'].values());require(all(b-a>=.05*bounds[0]-1e-9 for a,b in zip(xs,xs[1:])),'Consecutive ranked centroid positions must be separated horizontally by at least 5% of diagram width.')
 if cid=='C-036':
  def interior(p):return all(1e-9<v<b-1e-9 for v,b in zip(p,bounds))
  polygons={k:[points[v] for v in ids] for k,ids in regions.items()}
  for pair in inp['edges']:
   a,b=[points[v] for v in pair]
   require(all(interior(points[v]) for v in pair),'Both endpoints of every extended source edge must lie inside the frame so both extensions continue through the diagram.')
   contacts=assess_extra_contacts(points,[(u,v) for ids in regions.values() for u,v in zip(ids,ids[1:]+ids[:1])],pair)
   require(contacts['acceptable'],'Beyond each original source edge, the line must not overlap other boundaries or only touch another vertex.')
 # Existing 5% region-area filters already govern C036; C042 is a one-way
 # centroid ray, assessed only on regions actually entered by that ray.
 if cid=='C-042':
  ids=regions[inp['start_region']];poly=[points[v] for v in ids]
  from taxonomy_geometry_20261112 import centroid
  from taxonomy_geometry_20261112 import inside
  a=centroid(poly);require(inside(a,poly),'The starting centroid must lie inside its stated region.');b=(a[0]+bounds[0],a[1]);crossed={f:[points[v] for v in regions[f]] for f in ev['crossed_regions']}
  quality=assess_crossed_regions(crossed,a,b,bounds[0]*bounds[1])
  require(quality['acceptable'],'For each region entered by the centroid ray, the supporting line must leave at least 5% of that region on each side; no whole-diagram area floor.')
 return {'acceptable':not failures,'checks':checks,'failures':failures}
