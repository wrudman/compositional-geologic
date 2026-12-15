"""Balance original meeting-point locations before a union."""
POLICY='For one tested point, balance interior/frame location jointly with Yes/No within each local × global setting where feasible. For multiple points, prefer at least half interior points and at most one frame corner. Preserve answer-count quotas and all geometric bounds.'
def assess(inputs,points,bounds):
 locations=[]
 for v in inputs['input_vertex_ids']:
  x,y=points[v];w,h=bounds;ox=min(abs(x),abs(x-w))<1e-8;oy=min(abs(y),abs(y-h))<1e-8
  locations.append('frame_corner' if ox and oy else 'frame_edge' if ox or oy else 'interior')
 return {'meeting_point_locations':locations,'meeting_location_preferred':locations.count('interior')*2>=len(locations) and locations.count('frame_corner')<=1}
