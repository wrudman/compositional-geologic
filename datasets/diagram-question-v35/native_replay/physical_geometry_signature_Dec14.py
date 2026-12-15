"""Label-free geometry signature ignoring unreferenced collinear degree-two subdivision."""
import hashlib

def signature(graph):
 points={v['id']:(round(float(v['x']),9),round(float(v['y']),9)) for v in graph['vertices']};edges=set()
 for r in graph['regions']:
  ids=r['vertex_ids']
  for a,b in zip(ids,ids[1:]+ids[:1]):edges.add(tuple(sorted((points[a],points[b]))))
 for _ in range(len(points)):
  adjacent={}
  for a,b in edges:adjacent.setdefault(a,set()).add(b);adjacent.setdefault(b,set()).add(a)
  changed=False
  for v,ns in adjacent.items():
   if len(ns)!=2:continue
   a,b=tuple(ns);dx,dy=a[0]-v[0],a[1]-v[1];ex,ey=b[0]-v[0],b[1]-v[1]
   if abs(dx*ey-dy*ex)<1e-10 and dx*ex+dy*ey<0:
    edges.remove(tuple(sorted((a,v))));edges.remove(tuple(sorted((v,b))));edges.add(tuple(sorted((a,b))));changed=True;break
  if not changed:break
 return hashlib.sha256(repr(sorted(edges)).encode()).hexdigest()

def native_graph(m):return dict(vertices=[dict(id=v.num,x=v.p.x,y=v.p.y) for v in m.vertices],regions=[dict(vertex_ids=[e.tail.num for e in f.edges]) for f in m.faces if f.bounded])
