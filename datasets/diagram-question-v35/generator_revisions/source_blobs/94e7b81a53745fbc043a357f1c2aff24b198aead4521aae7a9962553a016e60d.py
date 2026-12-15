"""Readable vertex-distance rankings with fewer frame-corner shortcuts."""
POLICY='Prefer at least half the candidate vertices inside the frame, at most one candidate frame corner, and a non-corner reference point. Prefer adjacent distance ratios no greater than 2.0. Frame examples and larger valid gaps remain allowed at lower sampling priority; hard 1.2 ratios and 8%-diagonal minimum distances stay unchanged.'
def assess(inputs,distances,points,bounds):
 def location(v):
  x,y=points[v];w,h=bounds;onx=min(abs(x),abs(x-w))<1e-8;ony=min(abs(y),abs(y-h))<1e-8
  return 'frame_corner' if onx and ony else 'frame_edge' if onx or ony else 'interior'
 locs=[location(v) for v in inputs['vertex_ids']];ref=location(inputs['reference_vertex_id']);ds=sorted(distances);ratios=[b/a for a,b in zip(ds,ds[1:])]
 return {'candidate_vertex_locations':locs,'reference_vertex_location':ref,'candidate_frame_corner_count':locs.count('frame_corner'),'candidate_interior_count':locs.count('interior'),'adjacent_distance_ratios':ratios,'vertex_location_preferred':locs.count('interior')*2>=len(locs) and locs.count('frame_corner')<=1 and ref!='frame_corner','distance_gap_preferred':max(ratios)<=2}
