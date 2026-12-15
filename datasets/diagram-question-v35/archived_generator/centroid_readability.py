"""Prefer visually estimable region centroids; leave task bounds unchanged."""
import math
from taxonomy_geometry_20261112 import centroid,inside,poly_area,point_segment
IDS={'C-058','C-013','C-014','C-016','C-042','C-048','C-055'}
POLICY='Prefer centroid-bearing regions with centroid strictly inside, compactness at least 0.35, bounding-box fill at least 0.35, and convex-hull solidity at least 0.9. Downweight very thin or strongly concave shapes. These are sampling preferences, not workload bounds; retain distance and other task filters.'
def hull(points):
 ps=sorted(set(points))
 def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
 low=[];high=[]
 for p in ps:
  while len(low)>=2 and cross(low[-2],low[-1],p)<=0:low.pop()
  low.append(p)
 for p in reversed(ps):
  while len(high)>=2 and cross(high[-2],high[-1],p)<=0:high.pop()
  high.append(p)
 return low[:-1]+high[:-1]
def assess(cid,inputs,ev,points,regions):
 if cid=='C-013':names=inputs['candidate_regions']+[inputs['reference_region']]
 elif cid in {'C-016','C-048','C-058'}:names=inputs['candidate_regions']
 elif cid=='C-014':names=inputs['cycle_regions']
 elif cid=='C-042':names=[inputs['start_region']]
 elif cid=='C-055':names=[inputs['target_region']]+list(ev['center_distances'])
 else:return {'centroid_shape_preferred':True,'centroid_shape_records':[]}
 records=[]
 for name in dict.fromkeys(names):
  poly=[points[v] for v in regions[name]];area=poly_area(poly);center=centroid(poly);perimeter=sum(math.dist(a,b) for a,b in zip(poly,poly[1:]+poly[:1]));xs,ys=zip(*poly);box=(max(xs)-min(xs))*(max(ys)-min(ys));solidity=area/poly_area(hull(poly));compactness=4*math.pi*area/perimeter**2;fill=area/box
  internal=inside(center,poly) and min(point_segment(center,a,b) for a,b in zip(poly,poly[1:]+poly[:1]))>1e-8
  records.append({'region':name,'centroid':center,'inside':internal,'compactness':compactness,'box_fill':fill,'solidity':solidity,'preferred':internal and compactness>=.35 and fill>=.35 and solidity>=.9})
 return {'centroid_shape_preferred':all(r['preferred'] for r in records),'centroid_shape_records':records}
