"""Clarify a C-109 locator when another side shares only part of its neighbors."""
import re


def clarify(owner, edge, description, sides):
    neighbors = edge["meets"]
    if not neighbors or any(not face.bounded for face in neighbors):
        return description
    competitors = [side for side in sides if neighbors < side["meets"]]
    if not competitors:
        return description
    qualifier = re.match(r"the (left|right|lower|upper) edge ", description)
    if qualifier:
        direction = qualifier[1]
        axis = "x" if direction in ("left", "right") else "y"
        sign = 1 if direction in ("left", "lower") else -1
        far = max(sign * getattr(edge[key].p, axis) for key in ("a", "b"))
        if all(far <= min(sign * getattr(side[key].p, axis) for key in ("a", "b")) + 1e-9
               for side in competitors):
            return description
    names = sorted(face.letter for face in neighbors)
    if len(names) == 1:
        relation = "region " + names[0]
    else:
        relation = "regions " + ", ".join(names[:-1]) + " and " + names[-1]
    prefix = qualifier[0] if qualifier else "the edge "
    return f"{prefix}of {owner.letter} that borders only {relation}"
