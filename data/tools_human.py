"""
tools_human.py

A point-and-click vocabulary of exactly SEVEN verbs for solving map-region
problems. The seven verbs below are the whole public surface — there are no
lower-level getters to learn. Anything more specific (which corner, which walk
direction, how to order) is a *mode* of one of the seven, chosen in the UI, not
a separate verb.

THE SEVEN VERBS
---------------
    find        get a described object
                vertex:
                  one region            -> a corner of it
                  two or more regions   -> the point where they meet
                  the frame             -> a frame corner
                centroid:
                  one or more regions   -> their area centroid points
                edge:
                  one region + what lies opposite -> that edge
    neighbors   get regions
                  a point               -> the regions meeting there
                  a region              -> the regions bordering it
                                           (share an edge, touch at a corner,
                                            or in walking order from a corner)
                  an edge               -> the regions on either side of it
    draw        make a line             (segment, full line, or ray)
    intersect   ask a line what it hits (which regions, or another line)
    merge       join two or more edge-connected regions in one call
    measure     inspect selected geometry (length, angle, area, edge count,
                regions, or cycle orientation)
    sort        SEVERAL things -> them, ordered smallest -> largest

Everything in / everything out is a plain object (a Point, a Region, a Line, a
list, a number, or a boolean), so verbs chain by clicking.

SETUP
-----
    import tools_human as t
    t.setup(my_map)
"""

import map_helpers as _engine

TOOL_VERSION = "2026-11-22-centroid-incident-count"


# ==============================================================================
# SETUP
# ==============================================================================

def setup(map):
    """Load the diagram. Call once when the interface starts."""
    _engine.use_map(map)


# ==============================================================================
# VERB 1 — VERTEX     (get a point)
# ==============================================================================

def find(*objs, object="vertex", which="all", on_frame=None, only=None, position=None, frame_side=None):
    """Find a described vertex, edge, or an area centroid.

    For a meeting vertex, only the selected labeled regions may meet by default.
    Pass only=False to allow additional regions.

    Examples:
        find(A, object="vertex", which="rightmost")
        find(A, B, object="edge")
        find(A, "Outside", object="edge")
    """
    if object == "centroid":
        if objs and all(hasattr(obj, "segments") or isinstance(obj, (list, tuple)) for obj in objs):
            points = [_engine.edge_midpoint(edge) for edge in objs]
            return points[0] if len(points) == 1 else points
        if not objs or any(not _is_region(o) or not o.bounded for o in objs):
            raise ValueError("Select one or more bounded regions for centroid finding.")
        points = [_engine.centroid(region) for region in objs]
        return points[0] if len(points) == 1 else points
    if object == "edge":
        if only is not None:
            raise ValueError("The only option applies to vertices.")
        if any(not _is_region(obj) and obj != "Outside" for obj in objs):
            if len(objs) != 2 or only or position or frame_side:
                raise ValueError("Select two endpoints without region filters.")
            return _engine.edge_from_vertices(*objs)
        if frame_side is not None:
            if len(objs) != 1 or not _is_region(objs[0]) or only or position:
                raise ValueError("Select one region to find its edge on the frame.")
            return _engine.region_edge_on_frame(objs[0], frame_side)
        if len(objs) < 2:
            raise ValueError("Finding an edge requires two or more regions.")
        return _engine.edge_among(*objs, position=position)
    if object != "vertex":
        raise ValueError('object must be "vertex", "edge", or "centroid".')
    return vertex(*objs, which=which, on_frame=on_frame, only=True if only is None else only)


def vertex(*objs, which="all", on_frame=None, only=False):
    """
    Returns a vertex (or, with which="all", every vertex).

    ONE REGION            -> a corner of it, chosen by `which`:
        "all", "leftmost", "rightmost", "topmost", "bottommost",
        "sharpest", "widest"
    THE FRAME ("frame")   -> a frame corner, chosen by `which`:
        "all", "top_left", "top_right", "bottom_left", "bottom_right"
    TWO OR MORE REGIONS   -> the single point where they all meet
                             (omit on_frame to search all locations; multiple matches are ambiguous).

    Examples:
        vertex(A, which="rightmost")
        vertex("frame", which="top_left")
        vertex(E, C, on_frame=True)
    """
    if len(objs) == 1 and objs[0] == "frame":
        return _frame_corner(which)
    if len(objs) == 1:
        return _region_corner(objs[0], which)
    return _engine.vertex_overlap(*objs, on_frame=on_frame, only=only)


# ==============================================================================
# VERB 2 — EDGE       (get a boundary edge)
# ==============================================================================

def edge(region, *meets):
    """
    Return the unique edge of ``region`` that meets the supplied regions.

    Use the string ``"Outside"`` for the outside of the frame. A returned edge
    can contain several collinear topology segments but behaves as one
    question-level edge.

    Examples:
        edge(A, B)
        edge(A, B, C)
        edge(A, "Outside")
    """
    return _engine.edge_by_meeting(region, *meets)


# ==============================================================================
# VERB 3 — NEIGHBORS     (get regions)
# ==============================================================================

def neighbors(obj, kind="edge", start=None, go_counterclockwise=True, contact="edge"):
    """
    Returns the regions related to the selection.

    A POINT                  -> every region that meets at that point.
    A POINT, kind="ordered"  -> incident regions around the point, beginning
        with the selected region (start). Choose either direction.
    AN EDGE                  -> the labeled regions inside the frame on either
                                side of the edge.
    A REGION, kind="edge"    -> regions sharing a full edge (a border).
    A REGION, kind="vertex"  -> regions touching only at a corner.
    A REGION, kind="ordered" -> the bordering regions in walking order;
        give start=<a corner> and go_counterclockwise=<True/False>.
        (CCW -> regions on the right; CW -> regions on the left. Returns []
        if a corner where 3+ regions meet makes the order ambiguous.)

    Examples:
        neighbors(p)
        neighbors(some_edge)
        neighbors(A, "edge")
        neighbors(A, "vertex")
        neighbors(A, "ordered", start=p, go_counterclockwise=True)
    """
    if _is_point(obj):
        regions = _engine.regions_at(obj)
        if kind == "ordered":
            # RebuildActiveTopology stores incident faces counterclockwise.
            if start not in regions:
                raise ValueError("Select a starting region that meets the vertex.")
            if not go_counterclockwise:
                regions.reverse()
            first = regions.index(start)
            return regions[first:] + regions[:first]
        return regions
    if _is_edge(obj):
        return _engine.regions_along_edge(obj)
    if kind == "edge":
        return _engine.edge_neighbors(obj)
    if kind == "vertex":
        return _engine.vertex_only_neighbors(obj)
    if kind == "both":
        return _engine.edge_neighbors(obj) | _engine.vertex_only_neighbors(obj)
    if kind == "ordered":
        return _boundary_walk(obj, start, go_counterclockwise, contact)
    raise ValueError('kind must be "edge", "vertex", "both", or "ordered".')


# ==============================================================================
# VERB 3 — DRAW     (make a line)
# ==============================================================================

def draw(a, b=None, kind="segment", extension_direction=None):
    if extension_direction is not None:
        if b is None:
            segments = getattr(a, "segments", (a,))
            points = [v for e in segments for v in (e.tail,e.head)]
            a,b = max(((x,y) for x in points for y in points),key=lambda pair:_engine.dist(*pair))
        return _engine.extend_piece(a,b,extension_direction)

    """
    Draws a line you can then intersect with regions.

      * an EDGE                 -> draw(edge)            (uses the edge's ends)
      * TWO vertices            -> draw(p, q)
      * ONE vertex + direction  -> draw(p, "up"/"down"/"left"/"right")  (a ray)

    kind: "segment" (default) or "full" (the infinite line through the points).
          (kind is ignored when drawing a ray.)
    """
    if b is None and isinstance(a, (list, tuple)) and a:
        points = [endpoint for segment in a for endpoint in (segment.tail, segment.head)]
        pa, pb = max(
            ((first, second) for first in points for second in points if first is not second),
            key=lambda pair: _engine.dist(pair[0], pair[1]),
        )
        line = _engine.extend(pa, pb) if kind == "full" else _engine.segment(pa, pb)
        line['source_edge_endpoints'] = (pa.p, pb.p)
        return line
    if b is None and hasattr(a, "head") and hasattr(a, "tail"):
        pa, pb = a.tail, a.head
        line = _engine.extend(pa, pb) if kind == "full" else _engine.segment(pa, pb)
        line['source_edge_endpoints'] = (pa.p, pb.p)
        return line
    if isinstance(b, str):
        return _engine.ray(a, b)
    if b is None:
        raise ValueError("draw needs an edge, two points, or a point and a direction.")
    return _engine.extend(a, b) if kind == "full" else _engine.segment(a, b)


# ==============================================================================
# VERB 4 — INTERSECT     (ask a line what it hits)
# ==============================================================================

def selected_vertices_message(line, selected, hits):
    count = len(hits)
    if len(selected) == 1:
        verb = "lies" if hits else "does not lie"
        return f"**{selected[0]}** {verb} on {line}."
    verb = "lies" if count == 1 else "lie"
    labels = f": **{', '.join(hits)}**" if hits else ""
    return f"**{count} of {len(selected)} selected vertices** {verb} on {line}{labels}."


def intersect(line, target="faces", *, vertices=None):
    """
    target = "faces"       -> regions the line passes through, in travel order
                              (a full/infinite line returns them unordered).
    target = "vertices"    -> selected diagram vertices lying on the path, in selection order
    target = another line  -> True/False: do the two lines cross?

    Examples:
        intersect(line, "faces")
        intersect(draw(p, q), draw(u, v))
    """
    if target == "edges":
        from sel_types import EdgeSel
        edges=_engine.crossed_edges(line)
        return [EdgeSel([e],e.leftFace if e.leftFace.bounded else e.reverse.leftFace,"crossed edge") for e in edges]
    if target == "vertices":
        if not vertices or len(set(map(id, vertices))) != len(vertices):
            raise ValueError("Select one or more distinct diagram vertices.")
        return _engine.line_vertices(line, vertices=vertices)
    if target == "faces":
        if isinstance(line, dict) and line.get("type") == "extend":
            return sorted(_engine.regions_crossed(line), key=lambda face: face.letter)
        return _engine.regions_in_order(line)
    if isinstance(target, dict) and "type" in target:
        return _engine.crosses(line, target)
    raise ValueError('target must be "faces", "vertices", "edges", or another drawn line.')


# ==============================================================================
# VERB 5 — MERGE     (join two bordering regions)
# ==============================================================================

def _crossed_edge_details(edges):
    """Raw geometry for saved traces; does not create visible edge labels."""
    return [{'segments':[{'tail_vertex_id':getattr(e.tail,'num',None),
                          'head_vertex_id':getattr(e.head,'num',None),
                          'tail':[float(e.tail.p.x),float(e.tail.p.y)],
                          'head':[float(e.head.p.x),float(e.head.p.y)]}
                         for e in edge.segments]} for edge in edges]


def merge(*regions):
    """
    Join any number of edge-connected regions in one call: merge(A, B, C).
    A list is also accepted: merge([A, B, C]). Vertex-only contact does not
    connect regions. The result supports area, side count, and neighbors.
    """
    return _engine.merge(*regions)


# ==============================================================================
# VERB 6 — MEASURE     (one object or a batch -> numeric values)
# ==============================================================================

def measure(*args, what, reference=None, merged_regions=(), line=None, area_sides="above_below", lines=None, direction=None, output=None):
    """
    Measure one object, or a list of objects in one call.

    A list returns values in input order. For angles, pass saved angle objects
    or (vertex, region) pairs. For distances, pass a list of targets plus an
    explicit reference of the same type (vertices or regions). Scalar calls
    retain their existing return type. Orientation still requires three points.

        measure([A, B, C], what="area")
        measure([a1, a2, a3], what="angle")
        measure([p, q, r], what="distance", reference=origin)

    what:
        "distance" a drawn line -> its length
                   (or two points -> the straight-line distance between them)
                   (or two regions -> the distance between their closest points)
        "angle"   a corner (its point + the region it belongs to)
                  -> the interior angle there, in degrees
        "area"    a region -> its area
        "parallel" two straight edges -> whether their supporting lines are distinct and parallel
        "convexity" one region or union -> True if convex, otherwise False
        "incident_edge_count" one diagram vertex -> edges leaving it, including the frame
        "angle_count" a region -> how many interior angles it has
        "edge_count" a region -> how many boundary edges it has
                     ("sides" is retained as a backwards-compatible alias)
        "frame_edge_count" a region -> how many of its edges lie on the frame
        "regions" the frame -> how many bounded regions are in the diagram
        "orientation" three or more ordered vertices -> clockwise or counterclockwise

    Examples:
        measure(L1, what="distance")
        measure(p, q, what="distance")    # distance between two points
        measure(p, edge, what="distance") # shortest distance to a finite edge
        measure(A, B, what="distance")    # distance between two regions
        measure(p, A, what="angle")       # angle at corner p inside region A
        measure(A, what="area")
        measure(A, what="edge_count")
        measure("frame", what="regions")
        measure(v1, v2, v3, what="orientation")
        measure(A, v1, v2, what="partial_cycle", direction="clockwise", output="angles")
    """
    if what == "partial_cycle":
        if len(args) != 3:
            raise ValueError("Select a region, a start vertex and an end vertex.")
        return _partial_cycle(*args, direction, output)
    if what == "parallel":
        raise ValueError("Parallel measurement is temporarily disabled.")
    items = list(args)
    if what == "vertex_to_centers":
        if not (_is_point(reference) and len(items) == 1 and isinstance(items[0], list)
                and items[0] and all(_is_region(region) for region in items[0])):
            raise ValueError("Select one point and one or more regions.")
        return [measure(reference, find(region, object="centroid"), what="distance") for region in items[0]]
    if what == "center_distance":
        if reference is not None and len(items) == 1 and isinstance(items[0], list):
            origin = find(reference, object="centroid")
            return [measure(origin, find(region, object="centroid"), what="distance") for region in items[0]]
        if len(items) != 2 or reference is not None:
            raise ValueError("Select two regions or a reference region and a list of regions.")
        return measure(*(find(region, object="centroid") for region in items), what="distance")
    if what == "extension":
        if len(items)!=1 or not isinstance(items[0],dict):raise ValueError("Choose an edge extension.")
        return _engine.edge_extension_lengths(items[0])
    if lines is not None:
        if what != "area" or len(items) != 1 or line is not None:
            raise ValueError("Select one region and the full lines to measure its pieces.")
        return _engine.partition_region_areas(items[0], lines)
    if line is not None:
        if what != "area" or len(items)!=1 or not _is_region(items[0]) or reference is not None:
            raise ValueError("Area by line requires one region and one full line.")
        return _engine.cut_region_areas(items[0],line,sides=area_sides)

    if what == "parallel":
        if len(items) != 2 or not all(_is_edge(e) or hasattr(e, "segments") for e in items):
            raise ValueError("Parallel requires exactly two straight edges.")
        return _engine.edges_parallel(*items)

    if what == "convexity":
        if len(items) != 1 or not _is_region(items[0]) or not getattr(items[0], "bounded", True):
            raise ValueError("Select exactly one bounded region or union for convexity.")
        return bool(_engine.is_convex(items[0]))

    if what == "incident_edge_count":
        if len(items) != 1 or not _is_point(items[0]):
            raise ValueError("Select exactly one diagram vertex for incident edge count.")
        return _engine.incident_edge_count(items[0], merged_regions=merged_regions)

    if len(items) == 1 and isinstance(items[0], (list, tuple)):
        batch = list(items[0])
        if not batch:
            raise ValueError("Select at least one object to measure.")
        if what not in ("angle", "area", "edge_count", "angle_count", "sides",
                        "frame_edge_count", "distance", "length"):
            raise ValueError(f'Batch measurement is not supported for {what}.')
        if what in ("distance", "length"):
            if reference is None:
                raise ValueError("Batch distance requires a reference vertex or region.")
            same_type = (_is_point(reference) and all(_is_point(x) for x in batch)
                         or _is_region(reference) and all(_is_region(x) for x in batch))
            if not same_type:
                raise ValueError("Reference and targets must all be vertices or all be regions.")
            return [measure(reference, obj, what="distance") for obj in batch]
        if reference is not None:
            raise ValueError("reference is only used for batch distance measurements.")
        if what == "angle":
            values = []
            for obj in batch:
                if hasattr(obj, "vertex") and hasattr(obj, "face"):
                    values.append(measure(obj.vertex, obj.face, what="angle"))
                elif isinstance(obj, (list, tuple)) and len(obj) == 2:
                    values.append(measure(*obj, what="angle"))
                else:
                    raise ValueError("Each angle needs a vertex and its region.")
            return values
        if not all(_is_region(obj) for obj in batch):
            raise ValueError("Select regions for area or edge-count measurements.")
        return [measure(obj, what=what) for obj in batch]

    if reference is not None:
        raise ValueError("Pass distance targets as a list when using reference.")

    if what in ("distance", "length"):
        if len(items) == 1 and isinstance(items[0], dict):   # a drawn line
            return _line_len(items[0])
        if len(items) == 2:
            for point, edge in (items, items[::-1]):
                if _is_point(point) and (_is_edge(edge) or hasattr(edge, "segments")):
                    return _engine.point_edge_distance(point, edge)
        if len(items) == 2 and _is_region(items[0]) and _is_region(items[1]):
            return _engine.region_dist(items[0], items[1])
        if len(items) != 2:
            raise ValueError('what="distance" requires a line, two points, two regions, or one point and one edge.')
        return _engine.dist(items[0], items[1])              # two points

    if what == "angle":
        import numpy as _np
        if len(items) == 1 and hasattr(items[0], "vertex") and hasattr(items[0], "face"):
            items = [items[0].vertex, items[0].face]
        if len(items) != 2 or not _is_point(items[0]) or not _is_region(items[1]):
            raise ValueError("Select one angle, or supply its vertex and region.")
        return _engine.angle_at(items[0], items[1]) * 180.0 / _np.pi

    if what in ("area", "edge_count", "angle_count", "sides", "frame_edge_count"):
        if len(items) != 1 or not _is_region(items[0]):
            raise ValueError("Select one region, or pass a list of regions.")

    if what == "area":
        return _engine.area(items[0])

    if what in ("edge_count", "angle_count", "sides"):
        return _engine.side_count(items[0])

    if what == "frame_edge_count":
        return _engine.frame_edge_count(items[0])

    if what == "regions":
        if len(items) != 1 or items[0] != "frame":
            raise ValueError('what="regions" requires the frame.')
        return _engine.region_count()

    if what == "orientation":
        if items and all(_is_region(obj) and obj.bounded for obj in items):
            items = [find(region, object="centroid") for region in items]
        if len(items) < 3 or not all(_is_point(p) for p in items):
            raise ValueError('what="orientation" requires at least three ordered points or three ordered regions.')
        return _engine.orientation(*items)

    raise ValueError(
        'what must be one of: distance, angle, area, edge_count, '
        'frame_edge_count, incident_edge_count, convexity, parallel, regions, orientation.'
    )


# ==============================================================================
# VERB 7 — SORT     (several things -> them, ordered smallest -> largest)
# ==============================================================================

def edge_length(edge):
    """Length of a selected edge; count each underlying segment once."""
    import math
    segments = getattr(edge, "segments", (edge,))
    if not segments or not all(_is_edge(e) for e in segments):
        raise ValueError("Select edges for edge-length sorting.")
    unique = {tuple(sorted((id(e.tail), id(e.head)))): e for e in segments}
    return math.fsum(_engine.dist(e.tail, e.head) for e in unique.values())


def neighbor_rank_message(regions, contact):
    rows = ", ".join(f"{r.letter} ({len(neighbors(r, contact))})" for r in regions)
    return f"Regions from fewest to most neighbors: **{rows}**."


def sort(items, by, reference=None, *, grouped=False, contact="both"):
    """
    Put several objects in and get them back in order, smallest -> largest.
    Sort only ranks things that have a numeric size.
    With grouped=True, return a list of tied groups instead of a flat list.
    Ties use unrounded values with a numerical tolerance (absolute 1e-9,
    relative 1e-12; angles are compared in radians). Each member is compared
    to the first value of its group so approximate equality cannot chain.

    by:
        "angle"       saved angle objects by interior angle
                      (or corners of a region with `reference` set to that region)
        "area"        regions, by area
        "edge_count"  regions, fewest to most edges
        "center_left_right", "center_right_left", "center_top_bottom",
        "center_bottom_top"  regions, by area-centroid position
        "edge_length" selected edges, shortest to longest
        "left_right"  points, left to right
        "top_bottom"  points, top to bottom
        "bottom_top"  points, bottom to top
        "distance"    points, by distance from `reference` (a point)

    Examples:
        sort([a1, a2, a3, a4], by="angle")
        sort([A, B, C], by="area")
        sort([u, v, w], by="left_right")
        sort([u, v, w], by="distance", reference=p)
    """
    if by == "angle":
        def key(item):
            if hasattr(item, "vertex") and hasattr(item, "face"):
                return _engine.angle_at(item.vertex, item.face)
            return _engine.angle_at(item, reference)
    elif by == "edge_length":
        if len(items) < 2:
            raise ValueError("Select two or more edges.")
        key = edge_length
    elif by == "area":
        key = _engine.area
    elif by == "neighbor_count":
        if contact not in ("edge", "vertex", "both"):
            raise ValueError("Choose edge, vertex, or both for neighbor contact.")
        key = lambda region: len(neighbors(region, contact))
    elif by == "edge_count":
        key = _engine.side_count
    elif by in ("center_left_right", "center_right_left", "center_top_bottom", "center_bottom_top"):
        def key(region):
            center = _engine.centroid(region).p
            return {"center_left_right": center.x, "center_right_left": -center.x,
                    "center_top_bottom": -center.y, "center_bottom_top": center.y}[by]
    elif by == "left_right":
        key = _engine.x_of
    elif by == "top_bottom":
        key = lambda point: -_engine.y_of(point)
    elif by == "bottom_top":
        key = _engine.y_of
    elif by == "distance":
        key = lambda v: _engine.dist(v, reference)
    else:
        raise ValueError('by must be one of: angle, area, edge_length, left_right, top_bottom, bottom_top, distance.')
    ordered = sorted(items, key=key)
    if not grouped:
        return ordered
    import math
    groups = []
    anchor = None
    for item in ordered:
        value = key(item)
        if not groups or not math.isclose(value, anchor, rel_tol=1e-12, abs_tol=1e-9):
            groups.append([item])
            anchor = value
        else:
            groups[-1].append(item)
    return groups


# ==============================================================================
# PRIVATE IMPLEMENTATION  (not part of the vocabulary)
# ==============================================================================

def _is_point(o):
    return hasattr(o, "outarcs")

def _is_region(o):
    return hasattr(o, "edges") and hasattr(o, "bounded")

def _is_edge(o):
    # A half-edge has tail/head/reverse/leftFace. A region has .edges (no .tail);
    # a point has .outarcs. So this is unambiguous against the other selectables.
    return (hasattr(o, "tail") and hasattr(o, "head")
            and hasattr(o, "reverse") and hasattr(o, "leftFace"))


_CORNER_MODES = {
    "leftmost":   _engine.leftmost,
    "rightmost":  _engine.rightmost,
    "topmost":    _engine.topmost,
    "bottommost": _engine.bottommost,
    "sharpest":   _engine.sharpest_corner,
    "widest":     _engine.widest_corner,
}


def _region_corner(region, which):
    if which == "all":
        return _engine.vertices(region)
    if which not in _CORNER_MODES:
        raise ValueError(
            'region corner must be one of: "all", "leftmost", "rightmost", '
            '"topmost", "bottommost", '
            '"sharpest", "widest".')
    candidate = _CORNER_MODES[which](region)
    if which in ("leftmost", "rightmost"):
        value = lambda vertex: vertex.p.x
    elif which in ("topmost", "bottommost"):
        value = lambda vertex: vertex.p.y
    else:
        value = lambda vertex: _engine.angle_at(vertex, region)
    extreme = value(candidate)
    matches = sum(abs(value(vertex) - extreme) <= 1e-9
                  for vertex in set(region.trueVertices))
    if matches != 1:
        raise ValueError(f"Region {region.letter} has {matches} matching {which} corners.")
    return candidate


def _frame_corner(which):
    pts = {
        "bottom_left":  _engine.frame_corner("bottom_left"),
        "bottom_right": _engine.frame_corner("bottom_right"),
        "top_right":    _engine.frame_corner("top_right"),
        "top_left":     _engine.frame_corner("top_left"),
    }
    if which == "all":
        return list(pts.values())
    if which in pts:
        return pts[which]
    raise ValueError(
        'frame corner must be one of: "all", "top_left", "top_right", '
        '"bottom_left", "bottom_right".')


def _partial_cycle(face, start, end, direction, output):
    """Walk a bounded face from start to end. Straight junctions split contacts, not sides."""
    edges = getattr(face, "edges", ())
    vertices = [edge.tail for edge in edges]
    if not getattr(face, "bounded", False) or start not in vertices or end not in vertices or start is end:
        raise ValueError("Choose two distinct boundary vertices of the selected region.")
    index = vertices.index(start)
    if direction in ("left", "right"):
        sign = -1 if direction == "left" else 1
        steps = [step for step in (-1, 1)
                 if sign * (vertices[(index + step) % len(edges)].p.x - start.p.x) > 1e-9]
        if len(steps) != 1:
            raise ValueError("The initial direction must identify exactly one outgoing side.")
        step = steps[0]
    elif direction in ("clockwise", "counterclockwise"):
        step = 1 if direction == "counterclockwise" else -1
    else:
        raise ValueError("Choose a traversal direction.")
    corners = set(face.trueVertices)
    path = [start]
    neighbors = set()
    while vertices[index] is not end:
        edge = edges[index if step == 1 else index - 1]
        neighbor = edge.reverse.leftFace
        if neighbor.bounded:
            neighbors.add(neighbor)
        index = (index + step) % len(edges)
        vertex = vertices[index]
        if vertex in corners or vertex is end:
            path.append(vertex)
    if output == "edges":
        return len(path) - 1
    if output in ("vertices", "angles"):
        return len(path) - 2
    if output == "regions":
        return len(neighbors)
    if output == "directions":
        deltas = [b.p.x - a.p.x for a, b in zip(path, path[1:])]
        if any(abs(dx) <= 1e-9 for dx in deltas):
            raise ValueError("The path includes a vertical side with no left or right direction.")
        return ["Left" if dx < 0 else "Right" for dx in deltas]
    raise ValueError("Choose a partial cycle output.")


def _boundary_walk(face, start_vertex, go_counterclockwise, contact="edge"):
    """Follow boundary half-edges, sweeping exterior sectors at each junction."""
    import math
    import Graph

    edges = face.edges
    start = next((i for i, edge in enumerate(edges)
                  if edge.tail is start_vertex or (hasattr(edge.tail, "p") and hasattr(start_vertex, "p")
                      and Graph.vecDist(edge.tail.p, start_vertex.p) < 1e-9)), None)
    if start is None:
        return []
    if contact not in {"edge", "vertex", "both"}:
        raise ValueError("Choose a valid contact type.")
    order = list(range(start, len(edges))) + list(range(start))
    if not go_counterclockwise:
        order.reverse()

    def fan(index):
        incoming, outgoing = edges[index - 1], edges[index]
        vertex = outgoing.tail
        arcs = sorted(vertex.outarcs, key=lambda arc: math.atan2(
            arc.head.p.y - vertex.p.y, arc.head.p.x - vertex.p.x))
        first, last = arcs.index(incoming.reverse), arcs.index(outgoing)
        sectors = [arcs[(first + j) % len(arcs)].leftFace
                   for j in range((last - first) % len(arcs))]
        return sectors if go_counterclockwise else reversed(sectors)

    if contact == "vertex":
        eligible = _engine.vertex_only_neighbors(face)
        result = []
        for index in order:
            arrival = index if go_counterclockwise else (index + 1) % len(edges)
            result.extend(region for region in fan(arrival) if region in eligible)
        return result

    result = []
    for index in order:
        neighbor = edges[index].reverse.leftFace
        if not result or result[-1] is not neighbor:
            result.append(neighbor)
        if contact == "both":
            arrival = (index + 1) % len(edges) if go_counterclockwise else index
            before = len(result)
            for region in fan(arrival):
                if result[-1] is not region:
                    result.append(region)
            if arrival == start and len(result) > before and result[-1] is result[0]:
                result.pop()
    return result


def _point_dist(a, b):
    import Graph as _g
    return _g.vecDist(a, b)


def _line_len(line):
    """Length of a drawn line. Meaningful for segments; rays/full lines reach
    the frame, so their 'length' is just the drawn extent."""
    if hasattr(_engine, "_line_endpoints"):
        a, b = _engine._line_endpoints(line)
    else:
        a, b = line["a"], line["b"]
    return _point_dist(a, b)


# The seven human verbs — the entire public vocabulary.
# ``vertex`` and ``edge`` remain compatibility helpers; new traces use ``find``.
VERBS = ["find", "neighbors", "draw", "intersect", "merge", "measure", "sort"]
