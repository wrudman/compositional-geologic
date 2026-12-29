"""Prefer less axis-aligned and less right-angled C079 junctions; no exclusions."""
import math
PREFERENCE_TEXT='Prefer less regular C-079 layouts, avoiding repeated axis-aligned junctions and several right-angle sectors. This is a sampling preference, not a hard geometric restriction; preserve local bounds and all identification/filter checks.'
def regularity_score(origin,neighbors):
 rays=sorted(set(round(math.atan2(y-origin[1],x-origin[0])%(2*math.pi),10) for x,y in neighbors))
 if not rays:return (1.,1.)
 tolerance=math.radians(10)
 axis_fraction=sum(min(t%(math.pi/2),math.pi/2-t%(math.pi/2))<=tolerance for t in rays)/len(rays)
 sectors=[(b-a)%(2*math.pi) for a,b in zip(rays,rays[1:]+rays[:1])]
 right_fraction=sum(abs(a-math.pi/2)<=tolerance for a in sectors)/len(sectors)
 return axis_fraction,right_fraction


def vertex_locator(graph, vertex_id, clockwise_regions):
    """Describe an incident region's clear extremum or a uniquely located junction."""
    import random

    points = {v["id"]: (v["x"], v["y"]) for v in graph["vertices"]}
    origin = points[vertex_id]
    incident = {f["label"]: set(f["vertex_ids"]) for f in graph["regions"]
                if vertex_id in f["vertex_ids"]}
    choices = []
    for label, vertices in incident.items():
        for axis, sign, name in ((0, 1, "rightmost"), (0, -1, "leftmost"),
                                 (1, 1, "topmost"), (1, -1, "bottommost")):
            gap = min(sign * (origin[axis] - points[v][axis]) for v in vertices - {vertex_id})
            fraction = gap / graph["bounds"][axis]
            if fraction >= 0.03:
                choices.append((fraction, label, name))
    if choices:
        _, label, name = max(choices)
        return f"the {name} vertex of region {label}"

    if set.intersection(*incident.values()) != {vertex_id}:
        return None
    names = sorted(incident)
    rng = random.Random(f"C-079:{origin}:{','.join(names)}")
    cycle = list(clockwise_regions)
    forbidden = set()
    if len(names) >= 4:
        for order in (cycle, cycle[::-1]):
            for start in range(len(order)):
                forbidden.add(tuple(order[start:] + order[:start]))
    while True:
        rng.shuffle(names)
        if tuple(names) not in forbidden and names != cycle and names != cycle[::-1]:
            break
    return "the vertex where regions " + ", ".join(names[:-1]) + ", and " + names[-1] + " meet"
