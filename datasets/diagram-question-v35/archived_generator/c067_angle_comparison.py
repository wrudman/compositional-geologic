"""Largest-only angle-size readability."""
POLICY='Largest/second-largest angle difference must be at least 5 degrees. Prefer a 10–40 degree difference; other valid gaps receive lower sampling priority. Balance answer positions. Only true polygon corner angles are candidates; straight boundary points are excluded.'
def assess(values):
 ordered=sorted(values);gap=ordered[-1]-ordered[-2] if len(ordered)>=2 else 0
 return {'largest_angle_gap_acceptable':len(ordered)>=2 and gap>=5-1e-8,'largest_angle_gap_preferred':10-1e-8<=gap<=40+1e-8,'largest_runner_up_gap_degrees':gap}
