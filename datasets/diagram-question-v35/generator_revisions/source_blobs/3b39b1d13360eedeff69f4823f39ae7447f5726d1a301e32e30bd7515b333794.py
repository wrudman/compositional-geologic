"""Prefer region layouts that read naturally as left-to-right ordering."""
from taxonomy_geometry_20261112 import centroid
POLICY='Prefer a clear horizontal spread: centroid x gaps >=8% of diagram width, horizontal spread >=35% of width and at least 80% of the vertical spread. For adjacent candidates, avoid near-complete horizontal overlap. Preserve the existing hard 5% centroid-x separation and workload bounds.'
def assess(inputs,points,regions,bounds):
 records=[]
 for name in inputs['candidate_regions']:
  ps=[points[v] for v in regions[name]];c=centroid(ps);records.append((c[0],c[1],min(p[0] for p in ps),max(p[0] for p in ps)))
 records.sort();gaps=[b[0]-a[0] for a,b in zip(records,records[1:])];span=records[-1][0]-records[0][0];vertical=max(r[1] for r in records)-min(r[1] for r in records);pair_checks=[]
 for a,b in zip(records,records[1:]):
  overlap=max(0,min(a[3],b[3])-max(a[2],b[2]))/min(a[3]-a[2],b[3]-b[2]);pair_checks.append({'vertical_offset':abs(a[1]-b[1]),'horizontal_overlap_fraction':overlap,'preferred':overlap<=.85})
 return {'horizontal_layout_preferred':min(gaps)>=.08*bounds[0]-1e-9 and span>=.35*bounds[0] and span>=.8*vertical and all(r['preferred'] for r in pair_checks),'centroid_x_gaps':gaps,'centroid_horizontal_spread':span,'centroid_vertical_spread':vertical,'adjacent_layout_checks':pair_checks}
