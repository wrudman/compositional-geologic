"""C118 reference preference and midpoint-comparison clarity range."""
MAX_MIDPOINT_DISTANCE_RATIO=2.0
POLICY='Prefer reference vertices off every candidate region boundary. Require second-nearest/nearest midpoint-distance ratio between 1.2 and 2.0, avoiding obvious approximately 3:1 contrasts. On-boundary references remain eligible but receive lower sampling priority; retain all other geometry filters and workload bounds.'
def preference(on_candidate_boundary,ratio):
 return (int(on_candidate_boundary),int(ratio>2.0),max(0,ratio-2.0),ratio)
