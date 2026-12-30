"""
geo_agent.py — Qwen3.5-9B answering GeoLogic survey questions with OPTIONAL tools.

The model sees the same 460x460 diagram a human participant saw. Each turn it may
either answer directly or call one of the seven survey verbs. A tool call is
executed against the real map, and the model receives back the participant-facing
output text PLUS the re-rendered diagram — exactly the two channels a human got.

Three experimental arms, selected with tool_mode:

    "auto"      tools offered, model chooses          (tool_choice="auto")
    "required"  tools offered, first call is forced   (tool_choice="required" on turn 0)
    "none"      no tool schemas in context at all     (image-only baseline)

SETUP (one time, on a compute node):

    uv pip install vllm --torch-backend=auto --extra-index-url https://wheels.vllm.ai/nightly
    pip install -U openai

    vllm serve Qwen/Qwen3.5-9B \
        --port 8000 --tensor-parallel-size 1 --max-model-len 131072 \
        --reasoning-parser qwen3 \
        --enable-auto-tool-choice --tool-call-parser qwen3_coder

    export OPENAI_BASE_URL="http://localhost:8000/v1"
    export OPENAI_API_KEY="EMPTY"

USAGE:

    import geo_env, geo_agent
    env = geo_env.Env(num_regions=8, seed=35)
    result = geo_agent.run_episode(
        env, "Which regions border region B along an edge?", tool_mode="auto")
    print(result["answer"])
    for turn in result["trace"]:
        print(turn["tool"], turn["args"], "->", turn["output"])
"""

import base64
import re
import json
from io import BytesIO


import geo_env
import copy

import os, sys, subprocess, tempfile

MODEL = "Qwen/Qwen3.5-9B"

# Thinking-mode sampling params, per the model card's best practices.
SAMPLING = dict(
    temperature=1.0,
    top_p=0.95,
    presence_penalty=1.5,
    max_tokens=10024,
)
EXTRA_BODY = {"top_k": 20}


# ============================================================
# SYSTEM PROMPTS — one per arm
# ============================================================
_PREAMBLE = """You are answering questions about a geologic map diagram.

The diagram shows lettered regions (A, B, C, ...) inside a square frame.
"""

_TOOL_FEEDBACK = """After each tool call you will receive the tool's output and an updated diagram
showing the result highlighted.
"""

_ANSWER_RULES = """When you are ready, give your final answer on its own line in the form:
ANSWER: <your answer>

Answer format rules:
- A set of regions: comma-separated labels, e.g. "A, C, F". If none, write "None".
- An ordered sequence: keep the order, e.g. "B, D, A".
- A number: just the number.
- Yes/no: "Yes" or "No"."""

SYSTEM_PROMPT_AUTO = _PREAMBLE + """
You have optional tools that operate on the diagram. You do not have to use them
— if you can answer from the image, just answer. Use a tool when it would make
you more confident.

""" + _TOOL_FEEDBACK + "\n" + _ANSWER_RULES

SYSTEM_PROMPT_FORCED = _PREAMBLE + """
You have tools that operate on the diagram. Start by calling a tool to establish
what you see in the image, then answer once the tool output settles the question.

""" + _TOOL_FEEDBACK + "\n" + _ANSWER_RULES

SYSTEM_PROMPT_NOTOOLS = _PREAMBLE + """
Answer from the diagram alone. Read it carefully before you commit.

""" + _ANSWER_RULES

# Backwards compatibility with anything that imported the old name.
SYSTEM_PROMPT = SYSTEM_PROMPT_AUTO

_SYSTEM_PROMPTS = {
    "auto": SYSTEM_PROMPT_AUTO,
    "required": SYSTEM_PROMPT_FORCED,
    "none": SYSTEM_PROMPT_NOTOOLS,
}
TOOL_MODES = tuple(_SYSTEM_PROMPTS)


# ============================================================
# TOOL SCHEMAS — the seven survey verbs
# ============================================================
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "find",
            "description": (
                "Find a described vertex, edge, region centroid, or edge midpoint.\n\n"
                "With object=\"centroid\": pass one or more distinct named edges for their midpoints (m1, m2, etc.) in selection order or find the area centroid of each distinct selected region, labeled c1, c2, etc. These are points usable in distance, sort, draw and orientation, not boundary vertices or angles.\n\n"
                "Returns a vertex (or, with which=\"all\", every vertex).\n\n"
                "ONE REGION            -> a corner of it, chosen by `which`:\n"
                "    \"all\", \"leftmost\", \"rightmost\", \"topmost\", \"bottommost\",\n"
                "    \"sharpest\", \"widest\"\n"
                "THE FRAME (\"frame\")   -> a frame corner, chosen by `which`:\n"
                "    \"all\", \"top_left\", \"top_right\", \"bottom_left\", \"bottom_right\"\n"
                "TWO OR MORE REGIONS   -> the unique vertex where exactly those labeled regions meet\n"
                "                         (use on_frame only if matches occur both on and off the frame).\n\n"
                "With object=\"edge\": supply two named diagram vertices in objs to find their existing edge, or find a shared boundary. For two matching edges, use left/right or upper/lower when clearly separated. For a frame edge, supply one region and frame_side. "
                "A returned edge can contain several collinear topology "
                "segments but behaves as one question-level edge.\n\n"
                "Examples:\n"
                "    find(A, object=\"vertex\", which=\"rightmost\")\n"
                "    find(\"frame\", object=\"vertex\", which=\"top_left\")\n"
                "    find(E, C, object=\"vertex\", on_frame=True)\n"
                "    find(A, B, object=\"edge\")\n"
                "    find(A, object=\"edge\", frame_side=\"top\")"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "frame_side": {"type": "string", "enum": ["top","bottom","left","right"], "description": "With one region, find its unique whole edge on this side of the frame."},
                    "position": {"type": "string", "enum": ["left","right","upper","lower"], "description": "Choose by position when two edges match."},
                    "objs": {
                        "type": "array", "items": {"type": "string"},
                        "description": "Region letters, named edges for midpoints, or two named vertices such as ['v1','v2'] for an edge. "
                                       "Use ['frame'] to find frame vertices.",
                    },
                    "object": {
                        "type": "string", "enum": ["vertex", "edge", "centroid"],
                        "description": "Default \"vertex\".",
                    },
                    "which": {
                        "type": "string",
                        "enum": ["all", "leftmost", "rightmost", "topmost", "bottommost",
                                 "bottom_left", "bottom_right", "top_left", "top_right",
                                 "sharpest", "widest"],
                        "description": "Default \"all\". The four diagonal corners apply only to the frame.",
                    },
                    "on_frame": {
                        "type": "boolean",
                        "description": "For two or more regions: whether the meeting "
                                       "point lies on the frame. Supply only when there are matches both on and off the frame.",
                    },
                },
                "required": ["objs"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "neighbors",
            "description": (
                "Returns the regions related to the selection.\n\n"
                "A POINT                  -> every region that meets at that point.\n"
                "AN EDGE                  -> the labeled regions inside the frame on either\n"
                "                            side of the edge. Use Find Edge first, then pass only its label as obj.\n"
                "A REGION, kind=\"edge\"    -> regions sharing a full edge (a border).\n"
                "A REGION, kind=\"vertex\"  -> regions touching only at a corner.\n"
                "A REGION, kind=\"ordered\" -> the bordering regions in walking order;\n"
                "    give start=<a corner>. For an ordered walk around a point, start defaults to the first incident region in label order. Both default to clockwise.\n"
                "    (CCW -> regions on the right; CW -> regions on the left. Returns []\n"
                "    if a corner where 3+ regions meet makes the order ambiguous.)\n\n"
                "Examples:\n"
                "    neighbors(p)\n"
                "    neighbors(some_edge)\n"
                "    neighbors(A, \"edge\")\n"
                "    neighbors(A, \"vertex\")\n"
                "    neighbors(A, \"ordered\", start=p, go_counterclockwise=True)"
            ),
            "parameters": {
                "type": "object",
                "required": ["obj"],
                "additionalProperties": False,
                "properties": {
                    "obj": {
                        "type": "string",
                        "description": "A region letter (e.g. 'A'), a labeled vertex "
                                       "name (e.g. 'v1'), or a labeled edge name "
                                       "(e.g. 'e1').",
                    },
                    "kind": {
                        "type": "string", "enum": ["edge", "vertex", "both", "ordered"],
                        "description": "For regions, defaults to edge. For an ordered walk around a vertex, use ordered. Omit for an edge.",
                    },
                    "start": {
                        "type": "string",
                        "description": "Optional starting region for an ordered walk around a vertex (first label by default). For an ordered region walk, supply a starting boundary vertex.",
                    },
                    "contact": {"type": "string", "enum": ["edge", "vertex", "both"], "description": "Contact type for an ordered region boundary walk."},
                    "go_counterclockwise": {
                        "type": "boolean",
                        "default": False,
                        "description": "Default false (clockwise). Set true for counterclockwise.",
                    },
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "draw",
            "description": (
                "Draw a segment between exactly two distinct labeled points, draw a ray from one "
                "point in a direction, or extend one or more existing named edges to the frame. "
                "Use Find Edge first if an edge is described by regions or endpoints."
            ),
            "parameters": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "vertices": {"type": "array", "items": {"type": "string"}, "minItems": 1,
                                 "maxItems": 2, "uniqueItems": True, "description": "Labeled vertices or centers."},
                    "kind": {"type": "string", "enum": ["segment", "full"],
                             "description": "Optional. Use segment for two points or full for named edges."},
                    "edges": {"type": "array", "items": {"type": "string"}, "minItems": 1,
                              "uniqueItems": True, "description": "Named edges to extend in input order."},
                    "extension_direction": {"type": "string", "enum": ["left", "right", "up", "down"],
                                            "description": "Omit to extend in both directions."},
                    "direction": {"type": "string", "enum": ["up", "down", "left", "right"],
                                  "description": "Ray direction. Supply exactly one point."},
                },
                "oneOf": [
                    {"required": ["vertices"], "properties": {"vertices": {"minItems": 2}, "kind": {"const": "segment"}},
                     "not": {"anyOf": [{"required": [key]} for key in ("edges", "direction", "extension_direction")]}},
                    {"required": ["vertices", "direction"], "properties": {"vertices": {"maxItems": 1}},
                     "not": {"anyOf": [{"required": [key]} for key in ("edges", "kind", "extension_direction")]}},
                    {"required": ["edges"], "properties": {"kind": {"const": "full"}},
                     "not": {"anyOf": [{"required": [key]} for key in ("vertices", "direction")]}},
                ],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "intersect",
            "description": (
                "Find the regions or vertices on a drawn path, or count proper edge crossings. "
                "Frame edges, endpoint touches, and overlaps do not count as crossings. "
                "For target vertices, supply one or more distinct diagram vertex labels to test."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "vertices": {"type": "array", "items": {"type": "string"}, "minItems": 1, "uniqueItems": True},
                    "line": {"type": "string", "description": "Line name, e.g. 'L1'."},
                    "target": {
                        "type": "string",
                        "enum": ["faces", "vertices", "edges"],
                        "description": "Default faces.",
                    },
                },
                "required": ["line"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "merge",
            "description": (
                "Join edge-connected regions into a labeled union, expand one existing union, or remove a named union with clear_union. The result "
                "behaves like any region: measure its area or sides, ask for its neighbors."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "regions": {"type":"array","items":{"type":"string"},"minItems":2,"uniqueItems":True,"description":"Edge-connected regions; may include one existing union to expand."},
                    "clear_union": {"type": "string", "description": "Remove just this union and restore its source regions."},
                    "region_a": {"type": "string"},
                    "region_b": {"type": "string"},
                },
                "oneOf": [{"required": ["regions"]}, {"required": ["region_a", "region_b"]}, {"required": ["clear_union"]}],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "measure",
            "description": (
                "Measure geometry. Distance uses the first point or region as reference, returning one value for two objects or a list for more. One point with regions measures to their centers. For point/edge distances either side may have multiple objects when the other has one. Use distinct objects in each selection. Area, angle and region counts of edges or angles support batches. Length measures named edges and drawn segments. For cut areas pass one region and lines.\n\n"
                "what:\n"
                "    \"length\" selected drawn segments or edges -> their lengths\n"
                "    \"distance\" two points -> the straight-line distance between them\n"
                "               (or two regions -> the distance between their closest points)\n"
                "    \"angle\"   a corner (its point + the region it belongs to)\n"
                "              -> the interior angle there, in degrees\n"
                "    \"area\"    a region -> its area\n"
                "    \"incident_edge_count\" one diagram vertex -> edges leaving the point, including frame edges, counting each edge once. Not for center points.\n"
                "    \"convexity\" one region or merged union -> whether it is convex.\n"
                "    \"angle_count\" one region -> number of interior angles\n"
                "    \"edge_count\" a region -> how many boundary edges it has\n"
                "    \"regions\" the frame -> how many bounded regions are in the diagram\n"
                "Examples:\n"
                "    measure(lines=[\"L1\"], what=\"length\")\n"
                "    measure(p, edge, what=\"distance\") # shortest distance to a finite edge\n"
                "    measure(p, q, what=\"distance\")    # distance between two points\n"
                "    measure(A, B, what=\"distance\")    # distance between two regions\n"
                "    measure(angles=[[\"A\", \"v1\"]], what=\"angle\")       # angle at v1 inside region A\n"
                "    measure(A, what=\"area\")\n"
                "    measure(A, what=\"edge_count\")\n"
                "    measure(regions=[\"FRAME\"], what=\"regions\")\n"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "what": {
                        "type": "string",
                        "enum": ["distance", "angle", "area", "angle_count", "edge_count",
                                 "incident_edge_count", "convexity", "regions", "length"],
                    },
                    "regions": {"type": "array", "uniqueItems": True, "items": {"type": "string"}},
                    "vertices": {
                        "type": "array", "uniqueItems": True, "items": {"type": "string"},
                        "description": "Labeled point names (v1, midpoint m1, or centroid c1). Centroids support distance and orientation, not interior-angle measurement or incident edge count.",
                    },
                    "edges": {"type":"array","uniqueItems":True,"items":{"type":"string"},"description":"Named edges for length or point-to-edge distances."},
                    "lines": {"type":"array","uniqueItems":True,"items":{"type":"string"},"description":"Existing edge extensions for cutting an area. For length, select drawn segments or individual added portions, e.g. L1/left, L1/right, L1/up or L1/down."},
                    "angles": {"type":"array","uniqueItems":True,"items":{"type":"array","items":{"type":"string"},"minItems":2,"maxItems":2},"description":"Ordered [region, vertex] pairs for angle measurement."},
                    "edge_distance": {"type":"string","enum":["closest","midpoint"]},
                    "region_distance": {"type":"string","enum":["closest","center_distance"]},
                    "area_sides": {"type":"string","enum":["above_below","left_right"],"description":"For area with a line: which two sides to measure. Default above_below."},
                    "edge": {"type": "string", "description": "A found edge label (e1, etc.). With what=distance, supply exactly one vertex/center in vertices to measure shortest distance to this finite edge."},
                    "line": {
                        "type": "string",
                        "description": "An existing edge extension, e.g. 'L1', for "
                                       "what=\"area\" to measure above/below areas of one region.",
                    },
                },
                "required": ["what"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "sort",
            "description": (
                "Put several objects in and get them back in order, smallest -> largest.\n"
                "Choose at least two distinct objects of one type. Distance requires a separate reference point and at least two distinct targets.\n\n"
                "by:\n"
                "    \"angle\"       saved angle objects by interior angle\n"
                "    \"area\"        regions, by area\n"
                "    \"neighbor_count\" regions, fewest to most neighbors including point contacts\n"
                "    \"left_right\"  points, left to right\n"
                "    \"top_bottom\"  points, top to bottom\n"
                "    \"distance\"    points, by distance from `reference` (a point)\n\n"
                "Examples:\n"
                "    sort([a1, a2, a3, a4], by=\"angle\")\n"
                "    sort([A, B, C], by=\"area\")\n"
                "    sort([u, v, w], by=\"left_right\")\n"
                "    sort([u, v, w], by=\"distance\", reference=p)"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "by": {
                        "type": "string",
                        "enum": ["angle", "area", "edge_length", "left_right", "top_bottom", "distance", "edge_count", "neighbor_count", "center_left_right", "center_top_bottom"],
                    },
                    "edges": {"type": "array", "items": {"type": "string"}, "minItems": 2, "uniqueItems": True, "description": "Two or more edge labels for by=edge_length, ordered shortest to longest."},
                    "regions": {"type": "array", "minItems": 2, "uniqueItems": True, "items": {"type": "string"}},
                    "vertices": {
                        "type": "array", "minItems": 2, "uniqueItems": True, "items": {"type": "string"},
                        "description": "Labeled point names, e.g. ['v1','c1']; centroid labels support position and distance sorting.",
                    },
                    "angles": {
                        "type": "array", "minItems": 2, "uniqueItems": True,
                        "items": {
                            "type": "array", "items": {"type": "string"},
                            "description": "[region_letter, vertex_name] pair naming a corner.",
                        },
                    },
                    "reference": {
                        "type": "string",
                        "description": "Reference point for distance sorting.",
                    },
                },
                "required": ["by"],
            },
        },
    },
]

# Cycle has its own public tool and shares the geometry implementation with Measure.
TOOLS.append({
    "type": "function",
    "function": {
        "name": "cycle",
        "description": "Check orientation through ordered points or region centers, or trace a region boundary between two vertices.",
        "parameters": {
            "type": "object",
            "properties": {
                "operation": {"type": "string", "enum": ["orientation", "trace_boundary"]},
                "vertices": {"type": "array", "items": {"type": "string"}},
                "regions": {"type": "array", "items": {"type": "string"}},
                "direction": {"type": "string", "description": "For trace_boundary only. Defaults to clockwise.", "enum": ["clockwise", "counterclockwise", "left", "right"]},
                "output": {"type": "string", "description": "For trace_boundary only. Use edges for the number of traversed edges. Defaults to directions (the left/right sequence).", "enum": ["directions", "edges", "vertices", "angles"]},
            },
            "required": ["operation"],
            "if": {"properties": {"operation": {"const": "orientation"}}},
            "then": {"not": {"anyOf": [{"required": ["direction"]}, {"required": ["output"]}]}},
        },
    },
})


# ============================================================
# DISPATCH — model arguments -> selection + env.run()
# ============================================================
def _vertex_by_name(env, name):
    """Resolve a vertex (v1) or derived centroid point (c1)."""
    points = list(env.res_map.vertices) + [a["obj"] for a in env.annotations if "obj" in a]
    for v in points:
        if env.point_names.get(id(v)) == name:
            if geo_env.union_helpers.vertex_inside_union(v, env._consumed_to_union_map()):
                raise ValueError(f"{name} is inside a merged region. Clear that union to use it again.")
            return v
    raise ValueError(f"No vertex named {name!r}. Find and label it first with find_vertex.")


def _line_by_name(env, name):
    for entry in env.lines:
        if entry[0] == name:
            return entry
    raise ValueError(f"No line named {name!r}. Draw it first with draw_line.")


def _select_angles(env, pairs):
    resolved = []
    for region, label in pairs:
        face = env.region(region)
        vertex = _vertex_by_name(env, label)
        if vertex not in face.trueVertices:
            raise ValueError(f"{label} is not a selectable corner of {region}.")
        resolved.append((vertex, face))
    for vertex, face in resolved:
        env.select_angle(vertex, face)


def dispatch(env, name, args):
    """Execute one model-issued tool call. Returns participant-facing text."""
    if name == "cycle" and args.get("operation") == "orientation" and ("direction" in args or "output" in args):
        raise ValueError("Use direction and output only with trace_boundary.")
    env.clear_selection()
    if name == "measure" and args.get("what") in ("orientation", "partial_cycle"):
        raise ValueError("Use Cycle for orientation or boundary tracing.")
    if name == "cycle":
        operation = {"orientation": "orientation", "trace_boundary": "partial_cycle"}[args["operation"]]
        args = {**args, "what": operation}
        name = "measure"

    if name == "find":
        objs = args.get("objs", [])
        if "on_frame" in args:
            if args.get("object", "vertex") != "vertex" or len(objs) < 2:
                raise ValueError("Frame filtering requires Find Vertex with at least two regions.")
            if not isinstance(args["on_frame"], bool):
                raise ValueError("Choose true or false for on_frame, or omit it.")
        if args.get("object") == "centroid":
            if set(args) - {"objs", "object"}:
                raise ValueError("Select one or more edges or one or more regions for Find Center.")
            if any(label.startswith("e") and label[1:].isdigit() for label in objs):
                if len(set(objs)) != len(objs):
                    raise ValueError("Select each edge only once.")
                edges = [_edge_by_name(env, label) for label in objs]
                for edge in edges:
                    env.select_edge(edge)
                return env.run("centroid", {})
            if not objs or any(r in ("frame", "Outside") for r in objs):
                raise ValueError("Select one or more bounded regions for centroids.")
            regions = [env.region(label) for label in objs]
            if len(set(regions)) != len(regions):
                raise ValueError("Select each region only once for Find Center.")
            for region in regions:
                env.select_region(region.letter)
            return env.run("centroid", {})
        if args.get("object") == "edge":
            unsupported = set(args) - {"object", "objs", "position", "frame_side"}
            if unsupported:
                raise ValueError("Unsupported Find Edge option: " + ", ".join(sorted(unsupported)))
            if len(objs) < 2 and not args.get("frame_side"):
                raise ValueError("Select regions sharing an edge, or one region and a frame_side.")
            if any(re.fullmatch(r"[vcmr]\d+", name) for name in objs):
                if len(objs) != 2 or set(args) - {"object", "objs"}:
                    raise ValueError("Select two endpoints without region filters.")
                vertices = [_vertex_by_name(env, name) for name in objs]
                segments = geo_env.T.find(*vertices, object="edge")
                env.select_edge(geo_env.EdgeSel(segments, None, "edge between " + " and ".join(objs)))
            else:
                env.select_edge(env.edge_among(*objs, position=args.get("position"), frame_side=args.get("frame_side")))
            return env.run("find edge", {"letters": objs, "position": args.get("position"), "frame_side": args.get("frame_side")})
        if args.get("object", "vertex") != "vertex":
            raise ValueError("Choose vertex, edge, or centroid for Find.")
        unsupported = set(args) - {"object", "objs", "on_frame", "which", "only"}
        if unsupported:
            raise ValueError("Unsupported Find Vertex option: " + ", ".join(sorted(unsupported)))
        if "which" in args and len(objs) != 1:
            raise ValueError("Choose a vertex position only for a single region or the frame.")
        if objs == ["frame"]:
            env.select_frame()
            return env.run("vertex", {"which": args.get("which", "all")})
        regions = [env.region(label) for label in objs]
        if not regions or len(set(regions)) != len(regions):
            raise ValueError("Select distinct regions, or select the frame.")
        if len(regions) >= 2:
            if args.get("only") is False:
                raise ValueError("Find Vertex requires exactly the selected labeled regions.")
            if "on_frame" in args and not geo_env.map_helpers.meeting_frame_filter_available(regions):
                raise ValueError("Use on_frame only when matches occur both on and off the frame.")
            vertex = geo_env.T.find(*regions, object="vertex", only=True, on_frame=args.get("on_frame"))
            if vertex is None:
                raise ValueError("No vertex matches the selected regions and frame setting.")
        elif args.get("which", "all") != "all":
            geo_env.T.find(regions[0], object="vertex", which=args["which"])
        for region in regions:
            env.select_region(region.letter)
        if len(regions) >= 2:
            return env.run("vertex", {"on_frame": args.get("on_frame")})
        return env.run("vertex", {"which": args.get("which", "all")})

    if name == "neighbors":
        if "edge" in args:
            raise ValueError("Use Find Edge first and pass its edge label as obj.")
        obj = args.get("obj")
        if not isinstance(obj, str) or not obj:
            raise ValueError("Select one region, vertex, or named edge.")
        if re.fullmatch(r"[cm][0-9]+", obj) or re.fullmatch(r"[cm][0-9]+", str(args.get("start", ""))):
            raise ValueError("Select a diagram vertex to find neighboring regions.")
        ccw = args.get("go_counterclockwise", False)
        ordered = args.get("kind") == "ordered"
        if not obj.startswith("e") and not ordered and {"start", "contact", "go_counterclockwise"}.intersection(args):
            raise ValueError("Choose ordered neighbors before specifying a start, contact type, or direction.")
        if obj.startswith("v"):
            if "contact" in args:
                raise ValueError("Contact type applies only to an ordered walk around a region.")
            vertex = _vertex_by_name(env, obj)
            if args.get("kind") == "ordered":
                unions = env._consumed_to_union_map()
                starts = {}
                for face in geo_env.T.neighbors(vertex):
                    starts.setdefault(unions.get(id(face), face).letter, face)
                start = args["start"] if "start" in args else min(starts, default=None)
                if start not in starts:
                    raise ValueError("Choose a starting region that meets the vertex.")
                env.select_vertex(vertex)
                return env.run("neighbors", {"vertex_start": starts[start], "ccw": ccw})
            env.select_vertex(vertex)
            return env.run("neighbors", {})
        if obj.startswith("e"):
            if set(args) != {"obj"}:
                raise ValueError("For an edge, pass only its label to list the bordering regions.")
            env.select_edge(_edge_by_name(env, obj))
            return env.run("neighbors", {})
        if ordered:
            if not args.get("start"):
                raise ValueError("Choose a starting vertex on the region boundary.")
            start = _vertex_by_name(env, args["start"])
            if start not in env.region(obj).vertices:
                raise ValueError(f"Choose a starting vertex on the boundary of {obj}.")
            env.select_region(obj)
            env.select_vertex(start)
            return env.run("neighbors",
                           {"kind": "ordered", "contact": args.get("contact", "edge"),
                            "ccw": ccw})
        env.select_region(obj)
        return env.run("neighbors", {"kind": args.get("kind", "edge")})

    if name == "draw":
        directions = ("left", "right", "up", "down")
        if "edges" in args:
            if args.keys() - {"edges", "kind", "extension_direction"} or args.get("kind", "full") != "full":
                raise ValueError("Select only existing edges to extend.")
            labels = args["edges"]
            if not isinstance(labels, list) or not labels or len(set(labels)) != len(labels):
                raise ValueError("Select one or more distinct edges to extend.")
            edges = [_edge_by_name(env, label) for label in labels]
            direction = args.get("extension_direction")
            if "extension_direction" in args:
                if direction not in directions:
                    raise ValueError("Choose left, right, up, or down.")
                axis = "x" if direction in ("left", "right") else "y"
                limit = env.maxX if axis == "x" else env.maxY
                for edge in edges:
                    a, b = env.edgesel_endpoints(edge)
                    lo, hi = sorted((getattr(a.p, axis), getattr(b.p, axis)))
                    if hi - lo < 1e-9:
                        raise ValueError(f"The edge cannot extend {direction} along its line.")
                    if (lo <= 1e-9 if direction in ("left", "down") else hi >= limit - 1e-9):
                        raise ValueError(f"The edge already reaches the frame in that direction.")
            for edge in edges:
                env.select_edge(edge)
            return env.run("draw line", {"style": "full line", "extension_direction": direction})

        vertices = args.get("vertices", [])
        if "direction" in args:
            if (args.keys() != {"vertices", "direction"} or args["direction"] not in directions
                    or not isinstance(vertices, list) or len(vertices) != 1):
                raise ValueError("A ray requires exactly one point and a direction.")
            env.select_vertex(_vertex_by_name(env, vertices[0]))
            return env.run("draw line", {"style": "ray", "ray_direction": args["direction"]})
        if (args.keys() - {"vertices", "kind"} or args.get("kind", "segment") != "segment"
                or not isinstance(vertices, list) or len(vertices) != 2 or vertices[0] == vertices[1]):
            raise ValueError("A segment requires exactly two distinct points. To extend, select named edges.")
        points = [_vertex_by_name(env, label) for label in vertices]
        for point in points:
            env.select_vertex(point)
        return env.run("draw line", {"style": "segment"})

    if name == "intersect":
        line = _line_by_name(env, args["line"])
        target = args.get("target", "faces")
        allowed = {"line", "target", "vertices"} if target == "vertices" else {"line", "target"}
        if target not in ("faces", "vertices", "edges") or args.keys() - allowed:
            raise ValueError("Choose faces, vertices, or edges for one drawn line.")
        if target == "vertices":
            labels = args.get("vertices")
            if not isinstance(labels, list) or not labels or not all(isinstance(v, str) for v in labels) or len(set(labels)) != len(labels):
                raise ValueError("Supply one or more distinct diagram vertex labels.")
            vertices = [_vertex_by_name(env, label) for label in labels]
            if any(v not in env.res_map.vertices for v in vertices):
                raise ValueError("Select diagram vertices.")
            for vertex in vertices:
                env.select_vertex(vertex)
        return env.run("intersect", {"line": line, "target": target})

    if name == "merge":
        if "clear_union" in args:
            if set(args) != {"clear_union"}:
                raise ValueError("Choose a single union to clear.")
            return env.run("merge", {"clear_union": args["clear_union"]})
        regions = args["regions"] if "regions" in args else [args["region_a"], args["region_b"]]
        faces = [env.region(label) for label in regions]
        if len(set(faces)) != len(faces):
            raise ValueError("Select distinct regions to merge.")
        error = geo_env.union_helpers.merge_selection_error(faces, env.unions)
        if error:
            raise ValueError(error)
        for region in regions:
            env.select_region(region)
        return env.run("merge", {})

    if name == "measure":
        env.validate_measure_selection(args)
        what = args["what"]
        if what == "partial_cycle":
            regions = args.get("regions", [])
            vertices = args.get("vertices", [])
            if len(regions) != 1 or len(vertices) != 2 or vertices[0] == vertices[1]:
                raise ValueError("Choose one region and two distinct boundary vertices in start-to-end order.")
            direction = args.get("direction", "clockwise")
            output = args.get("output", "directions")
            if output not in ("directions", "edges", "angles", "vertices"):
                raise ValueError("Choose directions, edges, angles, or vertices as the trace output.")
            env.select_region(regions[0])
            for vertex in vertices:
                env.select_vertex(_vertex_by_name(env, vertex))
            return env.run("measure", {"what": what, "direction": direction, "output": output})
        if what == "area" and (args.get("lines") or args.get("line")):
            region, = args["regions"]
            chosen = set(args.get("lines") or [args["line"]])
            eligible = geo_env.map_helpers.area_cutting_lines(env.lines)
            lines = {name: line for name, line in eligible.items() if name in chosen}
            if len(lines) != len(chosen):
                raise ValueError("Choose an existing edge extension for each cutting line.")
            env.select_region(region)
            if len(lines) == 1:
                return env.run("measure", {"what": what, "line": next(iter(lines.items())),
                                           "area_sides": args.get("area_sides", "above_below")})
            return env.run("measure", {"what": what, "lines": lines})
        if what == "length":
            for label in args.get("edges", []):
                env.select_edge(_edge_by_name(env, label))
            lines = {label: _line_by_name(env, label.split("/", 1)[0])[1] for label in args.get("lines", [])}
            return env.run("measure", {"what": what, "lines": lines})
        if what == "angle" and args.get("angles"):
            _select_angles(env, args["angles"])
            return env.run("measure", {"what": what})
        if what == "parallel":
            raise ValueError("Parallel measurement is temporarily disabled.")
        if what == "distance" and (args.get("edge") or args.get("edges")):
            edges = args.get("edges") or [args["edge"]]
            vertices = args.get("vertices", [])
            if (not vertices or min(len(vertices), len(edges)) != 1 or args.get("regions") or args.get("line")
                    or len(set(vertices)) != len(vertices) or len(set(edges)) != len(edges)):
                raise ValueError("Choose one point and one or more edges, or one edge and one or more points.")
            for label in vertices:
                env.select_vertex(_vertex_by_name(env, label))
            for label in edges:
                env.select_edge(_edge_by_name(env, label))
            return env.run("measure", {"what": what, "edge_distance": args.get("edge_distance", "closest")})
        if what == "convexity":
            if len(args.get("regions", [])) != 1 or args.get("vertices") or args.get("line"):
                raise ValueError("Convexity requires exactly one region or union.")
            env.select_region(args["regions"][0])
            return env.run("measure", {"what": what})
        if what == "incident_edge_count":
            if len(args.get("vertices", [])) != 1 or args.get("regions") or args.get("line"):
                raise ValueError("Incident edge count requires exactly one diagram vertex.")
            vertex = _vertex_by_name(env, args["vertices"][0])
            if getattr(vertex, "point_kind", None) in ("centroid", "midpoint"):
                raise ValueError("Select exactly one vertex to count its incident edges.")
            env.select_vertex(vertex)
            return env.run("measure", {"what": what})
        if what == "regions":
            env.select_frame()
        else:
            for r in args.get("regions", []):
                env.select_region(r)
            for vname in args.get("vertices", []):
                env.select_vertex(_vertex_by_name(env, vname))
        return env.run("measure", {"what": what, "region_distance": args.get("region_distance", "closest")})

    if name == "sort":
        by = args["by"]
        ref = args.get("reference")
        if by == "angle":
            field = "angles"
        elif by == "edge_length":
            field = "edges"
        elif by in ("area", "edge_count", "neighbor_count", "center_left_right", "center_top_bottom"):
            field = "regions"
        elif by in ("left_right", "top_bottom", "distance"):
            field = "vertices"
        else:
            raise ValueError(f"Unsupported sort order: {by}.")

        allowed = {"by", field}
        if by == "distance":
            allowed.add("reference")
        objects = args.get(field)
        if args.keys() - allowed or not isinstance(objects, list) or len(objects) < 2:
            raise ValueError(f"Select at least two distinct {field} for this sort.")
        if field == "angles":
            if any(not isinstance(obj, list) or len(obj) != 2 for obj in objects):
                raise ValueError("Identify each angle by its region and vertex.")
            identities = [tuple(obj) for obj in objects]
        else:
            identities = objects
        if len(set(identities)) != len(identities):
            raise ValueError("Select each sort target only once.")
        if by == "distance" and (not ref or ref in objects):
            raise ValueError("Select one reference point and at least two other points.")
        if by == "angle":
            _select_angles(env, objects)
            return env.run("sort", {"by": by})
        if by == "edge_length":
            for label in args["edges"]:
                env.select_edge(_edge_by_name(env, label))
            return env.run("sort", {"by": by})
        if by in ("area", "edge_count", "neighbor_count", "center_left_right", "center_top_bottom"):
            for r in args["regions"]:
                env.select_region(r)
            return env.run("sort", {"by": by})
        if by == "distance" and ref:
            env.select_vertex(_vertex_by_name(env, ref))   # reference goes first
        for vname in args["vertices"]:
            env.select_vertex(_vertex_by_name(env, vname))
        return env.run("sort", {"by": by})

    raise ValueError(f"Unknown tool {name!r}")


def _edge_by_name(env, name):
    for label, sel in env.named_edges:
        if label == name:
            return sel
    raise ValueError(f"No edge named {name!r}. Find it first with find(object='edge').")


# ============================================================
# AGENT LOOP
# ============================================================
def _image_content(img):
    buf = BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode()
    return {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}}


def _strip_old_images(messages):
    """Return a copy of messages where only the LAST image block survives.
    Text, tool calls, and tool outputs are all preserved."""
    msgs = copy.deepcopy(messages)

    # Find the index of the last message that carries an image.
    last_img_idx = None
    for i, m in enumerate(msgs):
        if isinstance(m.get("content"), list) and any(
                b.get("type") == "image_url" for b in m["content"]):
            last_img_idx = i

    for i, m in enumerate(msgs):
        if i == last_img_idx or not isinstance(m.get("content"), list):
            continue
        kept = [b for b in m["content"] if b.get("type") != "image_url"]
        dropped = len(m["content"]) - len(kept)
        if dropped:
            kept.append({"type": "text",
                         "text": "[earlier diagram omitted — see the current one below]"})
        m["content"] = kept

    return msgs


def _request_kwargs(tool_mode, turn, force_first_n=1):
    """Per-turn tools/tool_choice for each arm.

    'required' is forced on the first `force_first_n` turns only. If it stayed on
    for every turn the model could never emit a tool-free final answer and every
    episode would run to max_turns.
    """
    if tool_mode == "none":
        return {}                                   # no schemas in context at all
    if tool_mode == "auto":
        return {"tools": TOOLS, "tool_choice": "auto"}
    if tool_mode == "required":
        return {"tools": TOOLS,
                "tool_choice": "required" if turn < force_first_n else "auto"}
    raise ValueError(f"tool_mode must be one of {TOOL_MODES}, got {tool_mode!r}")


DEBUG_DIR = os.environ.get("GEO_DEBUG_DIR", tempfile.mkdtemp(prefix="geo_"))
_step = [0]


def _show(img, tag=""):
    """Save + display a render. Works in notebooks, iTerm2/kitty, or falls back to a path."""
    _step[0] += 1
    path = os.path.join(DEBUG_DIR, f"{_step[0]:03d}_{tag or 'step'}.png")
    img.save(path)

    # 1) Jupyter / IPython
    try:
        from IPython.display import display
        get_ipython()               # raises NameError outside IPython
        display(img)
        print(f"[img] {path}")
        return path
    except Exception:
        pass

    # 2) Inline in a graphics-capable terminal (iTerm2, kitty, WezTerm)
    try:
        if os.environ.get("TERM_PROGRAM") == "iTerm.app":
            import base64
            with open(path, "rb") as f:
                b64 = base64.b64encode(f.read()).decode()
            sys.stdout.write(f"\033]1337;File=inline=1;width=40:{b64}\a\n")
            sys.stdout.flush()
        elif os.environ.get("TERM", "").startswith("xterm-kitty"):
            subprocess.run(["kitty", "+kitten", "icat", path], check=False)
    except Exception:
        pass

    print(f"[img] {path}")
    return path


def _rule(text):
    print(f"\n{'=' * 60}\n{text}\n{'=' * 60}", flush=True)


def run_episode(env, question, max_turns=8, client=None,
                thinking=True, verbose=1, show_images=None,
                tool_mode="auto", force_first_n=1):
    """Let the model answer `question` about `env`.

    tool_mode: "auto"     tools offered, model chooses
               "required" first `force_first_n` turns must contain a tool call
               "none"     no tools in context; image-only baseline

    verbose: 0 = silent
             1 = tool calls and their outputs (the old verbose=True behavior)
             2 = adds the model's visible content each turn
             3 = adds reasoning_content and the raw message repr
    show_images: display renders inline. Defaults to (verbose >= 1).
    """
    if tool_mode not in _SYSTEM_PROMPTS:
        raise ValueError(f"tool_mode must be one of {TOOL_MODES}, got {tool_mode!r}")

    env.question_text = question
    if client is None:
        from openai import OpenAI
        client = OpenAI()
    verbose = int(verbose)
    if show_images is None:
        show_images = verbose >= 1

    if verbose:
        _rule(f"[{tool_mode}] Q: {question}")
    if show_images:
        _show(env.render(), f"initial_{tool_mode}")

    messages = [
        {"role": "system", "content": _SYSTEM_PROMPTS[tool_mode]},
        {"role": "user", "content": [
            _image_content(env.render()),
            {"type": "text", "text": question},
        ]},
    ]

    trace = []
    extra_body = dict(EXTRA_BODY)
    if not thinking:
        extra_body["chat_template_kwargs"] = {"enable_thinking": False}

    for turn in range(max_turns):
        response = client.chat.completions.create(
            model=MODEL,
            messages=_strip_old_images(messages),
            extra_body=extra_body,
            **_request_kwargs(tool_mode, turn, force_first_n),
            **SAMPLING,
        )
        msg = response.choices[0].message

        if verbose >= 3:
            print(f"\nRAW RESPONSE: {msg!r}", flush=True)
            reasoning = getattr(msg, "reasoning_content", None)
            if reasoning:
                print(f"\n--- turn {turn+1} thinking ---\n{reasoning}", flush=True)
        if verbose >= 2 and msg.content:
            print(f"\n--- turn {turn+1} content ---\n{msg.content}", flush=True)

        # Append only the final content, not reasoning_content — the model card's
        # best practice is to keep thinking out of multi-turn history.
        assistant_entry = {"role": "assistant", "content": msg.content or ""}
        if msg.tool_calls and tool_mode != "none":
            assistant_entry["tool_calls"] = [
                {"id": tc.id, "type": "function",
                 "function": {"name": tc.function.name,
                              "arguments": tc.function.arguments}}
                for tc in msg.tool_calls
            ]
        messages.append(assistant_entry)

        # In the "none" arm a stray tool call is ignored and treated as text.
        if not msg.tool_calls or tool_mode == "none":
            answer = _extract_answer(msg.content or "")
            final = env.render()
            if verbose:
                print(f"\nANSWER: {answer!r}  ({turn + 1} turns, "
                      f"{len(trace)} tool calls, mode={tool_mode})", flush=True)
            if show_images:
                _show(final, f"final_{tool_mode}")
            return {"answer": answer, "raw": msg.content, "trace": trace,
                    "messages": messages, "turns": turn + 1,
                    "tool_mode": tool_mode, "final_image": final}

        for tc in msg.tool_calls:
            try:
                args = json.loads(tc.function.arguments)
            except (TypeError, ValueError):
                args = {}
            try:
                output = dispatch(env, tc.function.name, args)
            except Exception as ex:
                output = (f"That tool call could not be completed ({ex}). "
                          "Check your arguments and try again.")
            trace.append({"tool": tc.function.name, "args": args, "output": output})
            if verbose:
                print(f"[turn {turn+1}] {tc.function.name}({args})\n"
                      f"    -> {output}", flush=True)

            messages.append({"role": "tool", "tool_call_id": tc.id, "content": output})

        # Show the updated diagram after this turn's tool calls.
        updated = env.render()
        if show_images:
            _show(updated, f"{tool_mode}_turn{turn+1}")
        last_turn = (turn == max_turns - 1)
        nudge = ("This is the updated diagram. You have no more tool calls left — "
                 "give your final answer now as 'ANSWER: ...'."
                 if last_turn else
                 "This is the updated diagram. Continue, or give your final answer "
                 "as 'ANSWER: ...'.")
        messages.append({"role": "user", "content": [
            _image_content(updated),
            {"type": "text", "text": nudge},
        ]})

    if verbose:
        print(f"\nHit max_turns ({max_turns}) with no final answer.", flush=True)
    final = env.render()
    if show_images:
        _show(final, f"final_incomplete_{tool_mode}")
    return {"answer": None, "raw": None, "trace": trace, "messages": messages,
            "turns": max_turns, "tool_mode": tool_mode, "final_image": final,
            "note": "hit max_turns without a final answer"}


def _extract_answer(text):
    for line in reversed(text.splitlines()):
        if line.strip().upper().startswith("ANSWER:"):
            return line.split(":", 1)[1].strip()
    return text.strip()


# ============================================================
# BATCH over a dataset
# ============================================================
def run_dataset(dataset_items, max_turns=8, client=None, verbose=False,
                tool_mode="auto", env_factory=None):
    """dataset_items: entries from dataset_24_balanced.json ('items').

    env_factory: callable(item) -> a fresh env. Defaults to geo_env.Env. Pass your
    own to run AnnotationEnv, a different addressing scheme, etc. A fresh env per
    item is mandatory: merge and draw mutate state.
    """
    if client is None:
        from openai import OpenAI
        client = OpenAI()
    env_factory = env_factory or (
        lambda item: geo_env.Env(num_regions=item["region_count"], seed=item["seed"]))
    results = []
    for item in dataset_items:
        q = item["question"]
        env = env_factory(item)
        out = run_episode(env, q["question_text"], max_turns=max_turns,
                          client=client, verbose=verbose, tool_mode=tool_mode)
        results.append({
            "pair_id": item.get("pair_id"),
            "question_id": q.get("question_id"),
            "tool_mode": tool_mode,
            "question": q["question_text"],
            "gold": q.get("answer"),
            "predicted": out["answer"],
            "n_tool_calls": len(out["trace"]),
            "tools_used": [t["tool"] for t in out["trace"]],
            "turns": out["turns"],
        })
        print(f"[{tool_mode}] {item.get('pair_id')}: {out['answer']!r} "
              f"(gold {q.get('answer')!r}, {len(out['trace'])} tool calls)")
    return results


def run_all_arms(dataset_items, modes=TOOL_MODES, **kw):
    """Run every arm over the same items and return one flat list of rows."""
    rows = []
    for mode in modes:
        rows += run_dataset(dataset_items, tool_mode=mode, **kw)
    return rows