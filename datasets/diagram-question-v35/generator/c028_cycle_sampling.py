"""Vertex-cycle readability and location sampling."""
from centroid_cycle_quality import assess as assess_geometry
POLICY='Require strictly convex cycles; reject self-intersecting cycles and turns less than 5 degrees away from straight or interior tip angles below 5 degrees. Prefer at least half the vertices inside the frame and at most one frame corner. Prefer cycles that do not coincide with a single region boundary. Randomize the start around the cycle; preserve clockwise/counterclockwise balance and adopted 3 / 5 / 7 vertex levels.'
def assess(inputs,points,bounds,regions=None):
 vs=inputs['vertex_ids'];quality=assess_geometry([points[v] for v in vs]);locations=[]
 quality['cycle_turn_acceptable']=quality['cycle_turn_acceptable'] and quality['cycle_convex'] and all(abs(t)<=175+1e-8 for t in quality['cycle_turn_degrees'])
 for v in vs:
  x,y=points[v];w,h=bounds;ox=min(abs(x),abs(x-w))<1e-8;oy=min(abs(y),abs(y-h))<1e-8
  locations.append('frame_corner' if ox and oy else 'frame_edge' if ox or oy else 'interior')
 matches=[name for name,vertices in (regions or {}).items() if len(vertices)==len(vs) and set(vertices)==set(vs)]
 return dict(quality,cycle_matches_region_boundary=matches,candidate_vertex_locations=locations,vertex_location_preferred=locations.count('interior')*2>=len(vs) and locations.count('frame_corner')<=1)
