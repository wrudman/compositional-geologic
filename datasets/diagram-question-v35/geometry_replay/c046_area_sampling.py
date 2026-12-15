"""Largest-area readability; candidate-count bounds remain unchanged."""
MIN_AREA_RATIO=1.2
PREFERRED_MIN_RATIO=1.4
PREFERRED_MAX_RATIO=2.0
POLICY='The largest candidate area must be at least 1.2 times the second largest. Prefer ratios from 1.4 to 2.0; ratios from 1.2 to 1.4 and above 2.0 remain valid but are sampled less often. Balance the correct answer position within each local × global setting. Smaller distractors need not differ by 1.2.'
def assess(values):
 areas=sorted(values,reverse=True)
 ratio=areas[0]/areas[1] if len(areas)>=2 and areas[1]>0 else 0
 return {'acceptable':len(areas)>=2 and min(areas)>0 and ratio>=MIN_AREA_RATIO-1e-9,'largest_runner_up_area_ratio':ratio,'preferred_area_gap':PREFERRED_MIN_RATIO-1e-9<=ratio<=PREFERRED_MAX_RATIO}
