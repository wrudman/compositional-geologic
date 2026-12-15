"""Location diversity for horizontal vertex rankings."""
POLICY='Prefer at least half the candidate vertices inside the frame and exclude frame corners that directly reveal the first or last position. Shuffle vertex labels independently of horizontal order. Keep horizontal gaps at least 5% of diagram width, unique locators, the 3% hard extremal gap and 5% preferred extremal gap; workload bounds unchanged.'
def assess(inputs,points,bounds):
 locations=[]
 for v in inputs['vertex_ids']:
  x,y=points[v];w,h=bounds;ox=min(abs(x),abs(x-w))<1e-8;oy=min(abs(y),abs(y-h))<1e-8
  locations.append('frame_corner' if ox and oy else 'frame_edge' if ox or oy else 'interior')
 return {'candidate_vertex_locations':locations,'vertex_location_preferred':locations.count('interior')*2>=len(locations) and locations.count('frame_corner')<=1}
