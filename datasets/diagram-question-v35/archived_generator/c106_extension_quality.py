"""Finite added-segment visibility and overlap checks for rightward extension."""
import math
POLICY='Each added segment must be at least 5% of the diagram diagonal, continue inside the frame to its first frame intersection, and have no positive-length overlap with any existing boundary, including the frame. Compare only the added portion; preserve the 1.2 largest/runner-up candidate-length separation constraint.'
def assess(inputs,points,regions,bounds):
 records=[];w,h=bounds;tol=1e-9
 for edge in inputs['extension_edges']:
  a,b=[points[v] for v in edge];start,end=(a,b) if a[0]<b[0] else (b,a);dx,dy=end[0]-start[0],end[1]-start[1]
  if dx<=tol:return {'extension_readable':False,'added_segment_records':records}
  ts=[(w-end[0])/dx]
  if dy>tol:ts.append((h-end[1])/dy)
  elif dy<-tol:ts.append(-end[1]/dy)
  t=min(ts);length=max(t,0)*math.hypot(dx,dy);finish=(end[0]+t*dx,end[1]+t*dy);mid=((end[0]+finish[0])/2,(end[1]+finish[1])/2)
  overlaps=[]
  for ids in regions.values():
   for u,v in zip(ids,ids[1:]+ids[:1]):
    c,d=points[u],points[v]
    if abs(dx*(c[1]-end[1])-dy*(c[0]-end[0]))>tol or abs(dx*(d[1]-end[1])-dy*(d[0]-end[0]))>tol:continue
    den=dx*dx+dy*dy;cs=[((p[0]-end[0])*dx+(p[1]-end[1])*dy)/den for p in [c,d]]
    if min(t,max(cs))-max(0,min(cs))>tol:overlaps.append([u,v])
  valid=t>0 and length>=.05*math.hypot(w,h)-tol and tol<mid[0]<w-tol and tol<mid[1]<h-tol and not overlaps
  records.append({'source_edge':edge,'added_start':end,'frame_end':finish,'length':length,'overlapping_boundaries':overlaps,'valid':valid})
 return {'extension_readable':bool(records) and all(r['valid'] for r in records),'added_segment_records':records}
