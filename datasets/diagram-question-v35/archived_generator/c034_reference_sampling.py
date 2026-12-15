"""Reference-edge diversity for finite-segment distance rankings."""
POLICY='Prefer reference edges off the frame and include oblique internal edges where feasible; retain some frame references. For multiple edges, prefer at least two distinct vertex rankings. These are sampling preferences; retain positive distances, adjacent ratios >=1.2 and unchanged workloads.'
def assess(inputs,distances,points,bounds):
 frame_count=0;oblique=0
 for u,v in inputs['edges']:
  a,b=points[u],points[v]
  onframe=any(abs(a[axis]-side)<1e-8 and abs(b[axis]-side)<1e-8 for axis,limit in enumerate(bounds) for side in (0,limit))
  frame_count+=onframe
  oblique+=not onframe and abs(a[0]-b[0])>1e-8 and abs(a[1]-b[1])>1e-8
 rankings=[tuple(sorted(range(len(row)),key=lambda j:row[j])) for row in distances]
 return {'reference_frame_edge_count':frame_count,'reference_oblique_internal_count':oblique,'distinct_reference_rankings':len(set(rankings)),'reference_ranking_preferred':len(rankings)==1 or len(set(rankings))>=2}
