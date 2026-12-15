"""Remove unreferenced degree-two collinear nodes after a genuine native union."""
import Graph,Split
from trial_native_transactions_Dec11 import validate_active
def collapse_collinear(protected):
 for _ in range(100):
  candidate=None
  for v in Split.vertices:
   if v.num in protected or len(v.outarcs)!=2:continue
   a,b=[e.head for e in v.outarcs];dx,dy=a.p.x-v.p.x,a.p.y-v.p.y;ex,ey=b.p.x-v.p.x,b.p.y-v.p.y
   if abs(dx*ey-dy*ex)<1e-9 and dx*ex+dy*ey<0:candidate=(v,a,b);break
  if candidate is None:return
  v,a,b=candidate;edge=Graph.Edge(a,b,True)
  for face in list(v.faces):
   incoming=next(i for i,e in enumerate(face.edges) if e.head is v);rotated=face.edges[incoming:]+face.edges[:incoming];forward=edge if rotated[0].tail is a else edge.reverse;face.edges=[forward]+rotated[2:];face.vertices=Graph.getVertices(face.edges);face.area=Graph.computeArea(face);face.convex=Graph.computeConvex(face);face.box=Graph.BoundingBox(face)
  Split.vertices.remove(v)
  if not validate_active():raise ValueError('collinear_cleanup_native_graph_check')
