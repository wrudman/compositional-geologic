"""Coordinate/topology reconstruction of a linear one-lap encounter sequence."""
import math

def from_graph(graph,target,start,point_contacts=True,counterclockwise=True,first_edge_start=False):
 points={v['id']:(v['x'],v['y']) for v in graph['vertices']};regions={f['label']:f['vertex_ids'] for f in graph['regions']};raw={f:set(zip(vs,vs[1:]+vs[:1])) for f,vs in regions.items()};vs=regions[target];i=vs.index(start);walk=[vs[(i+(1 if counterclockwise else -1)*j)%len(vs)] for j in range(len(vs))];sequence=[]
 def add(name):
  if not sequence or sequence[-1]!=name:sequence.append(name)
 for j,v in enumerate(walk+([walk[0]] if point_contacts and first_edge_start else [])):
  previous=walk[(j-1)%len(walk)];following=walk[(j+1)%len(walk)]
  if j==len(walk):return_count=len(sequence)
  if point_contacts and not (first_edge_start and j==0):
   endpoints={b if a==v else a for es in raw.values() for a,b in es if v in (a,b)};rays=sorted(endpoints,key=lambda w:math.atan2(points[w][1]-points[v][1],points[w][0]-points[v][0]));cursor=rays.index(previous);stop=rays.index(following)
   for _ in rays:
    if cursor==stop:break
    edge=(v,rays[cursor]) if counterclockwise else (rays[cursor],v)
    neighbor=next((f for f in regions if edge in raw[f]),'Outside')
    if neighbor!=target:add(neighbor)
    cursor=(cursor+(1 if counterclockwise else -1))%len(rays)
  if j==len(walk):
   if len(sequence)>return_count and sequence[-1]==sequence[0]:sequence.pop()
   break
  edge=(following,v) if counterclockwise else (v,following)
  add(next((f for f in regions if edge in raw[f]),'Outside'))
 return sequence
