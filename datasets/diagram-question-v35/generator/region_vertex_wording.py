"""Replace region-diagonal locators with short, identifiable diagram vertices."""

import re
import math

import Graph

import map_helpers
from extremal_vertex_clarity import MIN_EXTREMAL_GAP_FRACTION

_DIAGONAL = r"(?:top|bottom)[ -](?:left|right)"
REGION_CORNER = re.compile(
    rf"\bthe (?P<direction>{_DIAGONAL}) vertex of (?:region )?(?P<region>[A-Z])\b"
    rf"|\b(?:region )?(?P<owner>[A-Z])[’']s (?P<corner>{_DIAGONAL}) corner\b"
)


def locate(match, faces, bounds, target=None):
    owner = faces[match["region"] or match["owner"]]
    direction = (
        (match["direction"] or match["corner"]).replace("-", "_").replace(" ", "_")
    )
    target = target or map_helpers.diagonal_corner(owner, direction)
    x, y = target.p.x, target.p.y
    horizontal = next(
        (
            side
            for value, side in [(0, "left"), (bounds[0], "right")]
            if abs(value - x) < 1e-9
        ),
        None,
    )
    vertical = next(
        (
            side
            for value, side in [(0, "bottom"), (bounds[1], "top")]
            if abs(value - y) < 1e-9
        ),
        None,
    )
    if horizontal and vertical:
        return (
            f"the {vertical}-{horizontal} corner of the frame",
            dict(objs=["frame"], which=f"{vertical}_{horizontal}"),
            target,
        )
    incident = sorted(
        (f for f in target.faces if f.bounded), key=lambda f: (f is not owner, f.letter)
    )
    for face in incident:
        corners = face.trueVertices[1:]
        if target not in corners:
            continue
        for axis, word, sign, scale in [
            ("y", "topmost", 1, bounds[1]),
            ("y", "bottommost", -1, bounds[1]),
            ("x", "leftmost", -1, bounds[0]),
            ("x", "rightmost", 1, bounds[0]),
        ]:
            gap = min(
                sign * (getattr(target.p, axis) - getattr(v.p, axis))
                for v in corners
                if v is not target
            )
            if gap + 1e-9 >= MIN_EXTREMAL_GAP_FRACTION * scale:
                return (
                    f"the {word} vertex of region {face.letter}",
                    dict(objs=[face.letter], which=word),
                    target,
                )
    labels = sorted({f.letter for f in incident})
    if len(labels) >= 2:
        for on_frame in (None, bool(horizontal or vertical)):
            candidates = [
                v
                for v in set(owner.vertices)
                if {f.letter for f in v.faces if f.bounded} == set(labels)
                and (
                    on_frame is None or any(not f.bounded for f in v.faces) == on_frame
                )
            ]
            if candidates == [target]:
                names = (
                    " and ".join(labels)
                    if len(labels) == 2
                    else ", ".join(labels[:-1]) + ", and " + labels[-1]
                )
                place = (
                    ""
                    if on_frame is None
                    else (" on the frame" if on_frame else " off the frame")
                )
                args = dict(objs=labels)
                if on_frame is not None:
                    args["on_frame"] = on_frame
                return (
                    f"the vertex{place} where only regions {names} meet",
                    args,
                    target,
                )
    for face in incident:
        corners = face.trueVertices[1:]
        if target not in corners:
            continue
        angles = [(Graph.angleAtFace(v, face), v) for v in corners]
        for sign, word in [(1, "widest"), (-1, "sharpest")]:
            if min(
                sign * (Graph.angleAtFace(target, face) - angle)
                for angle, v in angles
                if v is not target
            ) >= math.radians(5):
                return (
                    f"the {word} corner of region {face.letter}",
                    dict(objs=[face.letter], which=word),
                    target,
                )
    alternatives = []
    for face in incident:
        corners = face.trueVertices[1:]
        if target not in corners:
            continue
        for axis, side, sign, scale in [
            ("x", "left", 1, bounds[0]),
            ("x", "right", -1, bounds[0]),
            ("y", "bottom", 1, bounds[1]),
            ("y", "top", -1, bounds[1]),
        ]:
            ordered = sorted(corners, key=lambda v: sign * getattr(v.p, axis))
            index = ordered.index(target)
            gap = (
                min(
                    abs(getattr(v.p, axis) - getattr(target.p, axis))
                    for v in corners
                    if v is not target
                )
                / scale
            )
            if 1 <= index <= 2 and gap >= MIN_EXTREMAL_GAP_FRACTION:
                ordinal = ["first", "second", "third"][index]
                alternatives.append(
                    (
                        index,
                        -gap,
                        f"the {ordinal} corner of region {face.letter} from the {side}",
                        dict(objs=[face.letter], which="all", rank=index, side=side),
                    )
                )
        for horizontal, cx in [("left", 0), ("right", bounds[0])]:
            for vertical, cy in [("bottom", 0), ("top", bounds[1])]:
                dist = lambda v: math.hypot(v.p.x - cx, v.p.y - cy)
                gap = min(dist(v) - dist(target) for v in corners if v is not target)
                if gap >= MIN_EXTREMAL_GAP_FRACTION * min(bounds):
                    ref = f"{vertical}-{horizontal}"
                    alternatives.append(
                        (
                            3,
                            -gap,
                            f"the corner of region {face.letter} nearest the {ref} frame corner",
                            dict(objs=[face.letter], which="all", nearest=ref),
                        )
                    )
    if alternatives:
        _, _, text, args = min(alternatives, key=lambda a: a[:3])
        return text, args, target
    raise ValueError(
        f"No unique region or meeting locator for vertex {target.num} of {owner.letter}"
    )


def revise_item(item, faces, bounds):
    """Resolve documented edge endpoints from their stored IDs when available."""
    overrides = {}
    for edge in item.get("edge_locator_checks", []):
        for desc, vid in zip(
            edge.get("endpoint_descriptions") or [], edge.get("endpoint_ids") or []
        ):
            for hit in REGION_CORNER.finditer(desc):
                owner = faces[hit["region"] or hit["owner"]]
                overrides[hit[0]] = next(v for v in owner.vertices if v.num == vid)
    changes = {}

    def substitute(text):
        def sub(hit):
            if hit[0] not in changes:
                changes[hit[0]] = locate(hit, faces, bounds, overrides.get(hit[0]))
            return changes[hit[0]][0]

        return REGION_CORNER.sub(sub, text)

    for field in ("question", "display_question"):
        item[field] = substitute(item[field])
    evidence = item.get("evidence", {})
    if "reference_descriptions" in evidence:
        evidence["reference_descriptions"] = [
            substitute(text) for text in evidence["reference_descriptions"]
        ]
    for record in item.get("edge_locator_checks", []):
        if record.get("description"):
            record["description"] = substitute(record["description"])
        if record.get("endpoint_descriptions"):
            record["endpoint_descriptions"] = list(
                map(substitute, record["endpoint_descriptions"])
            )
    for edge in item.get("edge_locator_checks", []):
        endpoints = edge.get("endpoint_descriptions") or []
        if len(endpoints) != 2 or not all(
            " frame corner" in text for text in endpoints
        ):
            continue
        face = faces[edge["owner"]]
        for axis, sign, side in [
            ("x", 1, "left"),
            ("x", -1, "right"),
            ("y", 1, "lower"),
            ("y", -1, "upper"),
        ]:
            corners = face.trueVertices[1:]
            extreme = min(sign * getattr(v.p, axis) for v in corners)
            ties = {
                v.num
                for v in corners
                if abs(sign * getattr(v.p, axis) - extreme) < 1e-9
            }
            if ties == set(edge["endpoint_ids"]):
                old = edge["description"]
                new = f"the {side} edge of region {face.letter}"
                for field in ("question", "display_question"):
                    item[field] = item[field].replace(old, new)
                edge.update(description=new, endpoint_descriptions=None)
                break
    return changes
