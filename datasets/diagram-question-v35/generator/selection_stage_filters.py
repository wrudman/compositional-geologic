"""Keep an actual filtering step in select-then-rank/search questions."""
import math
IDS={'C-055','C-079','C-100','C-118','C-121'}
def assess(cid,inp,ev,points,regions):
 if cid not in IDS:return {'acceptable':True,'checks':[],'failures':[]}
 def edges(vs):return list(zip(vs,vs[1:]+vs[:1]))
 raw={f:set(edges(vs)) for f,vs in regions.items()}
 def neighbors(f):return {g for g in regions if g!=f and any((b,a) in raw[g] for a,b in raw[f])}
 def all_neighbors(f):return {g for g in regions if g!=f and set(regions[g])&set(regions[f])}
 def corners(vs):
  return [v for i,v in enumerate(vs) if abs((points[v][0]-points[vs[i-1]][0])*(points[vs[(i+1)%len(vs)]][1]-points[v][1])-(points[v][1]-points[vs[i-1]][1])*(points[vs[(i+1)%len(vs)]][0]-points[v][0]))>1e-9]
 checks=[];fail=[]
 def check(ok,text):
  checks.append(text)
  if not ok:fail.append(text)
 if cid=='C-055':
  f=inp['target_region'];ns=all_neighbors(f);check(bool(set(regions)-ns-{f}),'At least one other region must not touch the target, even at a vertex, so neighbor selection is nontrivial.')
  ds=sorted(ev['center_distances'].values());check(bool(ds) and ds[0]>1e-9 and all(b/a>=1.2-1e-9 for a,b in zip(ds,ds[1:])),'Adjacent center-to-center distances in the ranking must have ratio at least 1.2; distances must be positive.')
 elif cid in {'C-100','C-118'}:
  f=inp['target_region'];ns=all_neighbors(f)-neighbors(f) if cid=='C-100' else neighbors(f)
  check(bool(set(regions)-ns-{f}),'At least one other region must fail the stated neighbor condition before ranking or nearest-midpoint selection.')
 elif cid=='C-079':
  v=inp['vertex_id'];ns={f for f in regions if v in corners(regions[f])};check(bool(set(regions)-ns),'At least one region must not have a counted interior angle at the selected vertex.')
 elif cid=='C-121':
  f=inp['target_region'];candidates=set(inp['candidate_regions'])
  check(candidates==neighbors(f),'All edge-neighbors are included in the shared-edge ranking; no candidate subset.')
 return {'acceptable':not fail,'checks':checks,'failures':fail}
