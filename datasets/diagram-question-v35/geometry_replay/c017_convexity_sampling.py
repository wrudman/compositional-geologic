"""Readable convexity decisions without binding answers to union size."""
POLICY='Every genuine union corner angle must differ from 180 degrees by at least 5 degrees; straight continuation points are not corners. Prefer convex unions with at least five corners over repeated triangles/rectangles, and nonconvex unions whose largest reflex angle is no greater than 270 degrees. Preserve balanced Yes/No within each local × global setting, connected simple unions and workload bounds.'
def assess(values):
 convex=all(a<180 for a in values);reflex=[a for a in values if a>180]
 return {'convexity_readable':bool(values) and all(abs(a-180)>=5-1e-8 for a in values),'convexity_layout_preferred':len(values)>=5 if convex else max(reflex)<=270,'maximum_reflex_degrees':max(reflex) if reflex else None}
