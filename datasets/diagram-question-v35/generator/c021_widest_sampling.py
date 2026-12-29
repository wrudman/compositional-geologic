"""Readable widest-angle identification before opening-direction judgement."""
POLICY='Largest/second-largest angle gap must be at least 10 degrees. Prefer a gap of 10–60 degrees and a widest angle below 180 degrees. Reflex-angle targets remain valid but rare; preserve the 15-degree direction-bisector tolerance and four-direction balance.'
def assess(values):
 ranked=sorted(values);gap=ranked[-1]-ranked[-2]
 return {'widest_gap_acceptable':gap>=10-1e-8,'widest_gap_preferred':10-1e-8<=gap<=60+1e-8,'widest_angle_degrees':ranked[-1],'widest_runner_up_gap_degrees':gap,'widest_nonreflex':ranked[-1]<180}
