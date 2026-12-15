"""Widest union angle: readable comparison and plain original-contact wording."""
POLICY='Largest/second-largest union angle gap must be at least 5 degrees. Prefer a 10–60 degree gap and no reflex angle above 270 degrees. Test whether the widest angle is at U’s unique specified extremal corner. Require a 3% diagram-width extremal-axis gap and prefer 5%. Keep Yes/No balanced across union sizes and backgrounds.'
def assess(values):
 ranked=sorted(values);gap=ranked[-1]-ranked[-2]
 return {'union_widest_gap_acceptable':gap>=5-1e-8,'union_widest_preferred':10-1e-8<=gap<=60 and ranked[-1]<=270,'union_widest_gap_degrees':gap,'union_widest_degrees':ranked[-1]}
def question(regions,extremum="rightmost"):
 names=' and '.join(regions) if len(regions)==2 else ', '.join(regions[:-1])+', and '+regions[-1]
 return f'Let U be the union of regions {names}. Is U’s widest interior angle at its {extremum} vertex?'
