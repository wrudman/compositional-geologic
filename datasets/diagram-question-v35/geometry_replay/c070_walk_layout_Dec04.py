"""Soft readability preferences for long angle-count walks."""
from collections import Counter
POLICY='For long C070 walks, prefer turns distributed across the path and several boundary interfaces, rather than a dense zigzag against one neighboring region. Prefer a unique start locator using the target region itself. Avoid repeated central-region/surrounding-grid constructions; retain all count, stop and geometry filters.'
def assess(V,inp):
 f=V.by[inp['target_region']];ids=V.bound[f];start=next(i for i,v in enumerate(ids) if v.num==inp['start_vertex_id']);sign=-1 if inp['traversal_direction']=='Clockwise' else 1;walk=[ids[(start+sign*j)%len(ids)] for j in range(len(ids))];stop=V.by[inp['stop_region']];end=next((j for j,v in enumerate(walk[1:],1) if v in V.cv[f] and v in V.bound[stop]),None)
 if end is None:return {'walk_layout_preferred':False}
 path=walk[:end+1];points=[v for v in path[1:-1] if v in V.cv[f]];counts=Counter()
 for a,b in zip(path,path[1:]):
  edge=next((e for e in f.edges if {e.tail.num,e.head.num}=={a.num,b.num}),None)
  if edge is not None:counts[edge.reverse.leftFace.letter if edge.reverse.leftFace.bounded else 'Outside']+=1
 dominant=max(counts.values(),default=0)/max(1,sum(counts.values()));sx=max(v.p.x for v in points)-min(v.p.x for v in points) if points else 0;sy=max(v.p.y for v in points)-min(v.p.y for v in points) if points else 0;minimum=min(((a.p.x-b.p.x)**2+(a.p.y-b.p.y)**2)**.5 for a,b in zip(path,path[1:]))
 return {'walk_layout_preferred':bool(len(points)<5 or (dominant<=.6 and sx>=.25 and sy>=.25 and minimum>=.035)),'dominant_boundary_neighbor_fraction':dominant,'counted_turn_span':[sx,sy],'minimum_walk_segment_length':minimum}
