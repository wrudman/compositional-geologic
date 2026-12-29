"""Internal test cases for new and extended human-survey tools on release v35."""
import json
import random
from pathlib import Path

from load_native_graph_Dec04 import load

RELEASE = Path(__file__).resolve().parents[1] / "datasets" / "diagram-question-v35"
# One released question per workflow; order progresses from selecting a point to composing operations.
GUIDE = {
    "C-008": ("Incident edge count", "Select the specified vertex. Choose Measure → incident edge count and run it. Each branch leaving the point counts once, including a frame edge."),
    "C-013": ("Find Center", "Select the reference region first, then the candidate regions. In Measure → Distance, choose Region centers (centroids). Order the labels by the reported distances."),
    "C-014": ("Cycle orientation", "Choose Region under Selection. Select the named regions in the order given, then run Cycle → Cycle orientation. The tool uses their centers and closes the cycle."),
    "C-017": ("Convexity", "Select the source regions and run Merge. Select the resulting union, then run Measure → convexity."),
    "C-034": ("Point-to-edge distance", "In Measure → Distance, select the named vertices and one reference edge. Run with Closest point on the edge, then select the next edge and run again. Enter a separate vertex ranking for each edge."),
    "C-043": ("Area of cut pieces", "Extend each named edge in both directions, in question order. Select the target region, choose Measure → area → Measure areas of cut pieces, and select the full lines. For one line, choose the sides named in the question. For multiple lines, enter the boundary-line labels of the largest piece."),
    "C-092": ("Line through vertices", "Extend the specified edge in both directions. Run Intersect on the line with vertices as the target. Check the named candidates individually. Count only the named candidates on the line. The output count refers to all returned vertices and excludes the source endpoints."),
    "C-106": ("Edge extension length", "Choose Measure → length and click the reference edge. Extend each remaining edge to the right, then click its added portion in length mode. Hover shows the portion being measured."),
    "C-107": ("Sort by edge length", "Select the named edges and run Sort → By edge length. Match the output labels to the edges named in the question."),
}

DEFINITIONS = """
**Point-to-edge distance.** Use the shortest distance to any point on the finite segment, including its endpoints.

**Area centroid.** A center marker is a measurement point. It can lie outside a concave region. Use Vertex selection to pick the marker.

**Extensions and cuts.** Extending an edge continues its straight line to the frame. An added segment starts at an endpoint of the original edge. For one cutting line, compare the two sides. For several cutting lines, each output row gives one piece’s area and the lines forming its sides.
"""


# Each row is one primary tool, with two question types where the release supports it.
TOOL_CASES = [
    ("C-008", "C-008"), ("C-013", "C-016"), ("C-014", "C-028"),
    ("C-017", "C-017"), ("C-034", "C-111"), ("C-043", "C-043"),
    ("C-092", "C-092"), ("C-106", "C-106"), ("C-107", "C-121"),
]
RAYS = [
    ("Dec12_007914", "leftmost", "D", "right", 2),
    ("Dec12_000362", "bottommost", "H", "up", 3),
]
GUIDE["Ray practice"] = ("Ray crossings", "Select the named vertex. Under Draw Line choose ray and the stated direction. Run Intersect on the ray with crossed edges as the target. Count only interior edges crossed after leaving the starting point.")
EXTRA_GUIDES = {
    "C-016": "Select the listed regions and run Sort → By center → Left to right.",
    "C-028": "Locate the named vertices, select them in the stated order, and run Cycle → Cycle orientation.",
    "C-111": "Use Measure → distance on one reference vertex and one candidate edge at a time. Compare the two distances for each edge before counting.",
    "C-121": "Identify the neighbors sharing edges with the target. Sort their shared edges by length and report the corresponding region labels.",
}


HIGH_LOCAL_ITEMS = (
    "Dec12_000317", "Dec12_000715", "Dec12_000658", "Dec12_000008",
    "Dec12_002730", "Dec12_000815", "Dec12_000467", "Dec12_007712", "Dec12_006775",
)
# The ray clears every subsequent vertex by at least 0.018 frame widths.
HIGH_LOAD_RAY = ("Dec12_000014", "rightmost", "H", "down", 6)


def positive_vertex_case(question, two_hits):
    """Build a three-candidate practice item from a native diagram with exact hits."""
    directory = Path(__file__).resolve().with_name("survey_preview_fixtures")
    filename = "two_hits.json" if two_hits else "one_hit.json"
    case = json.loads((directory / filename).read_text())
    case["graph_path"] = str(directory / case["graph_path"])
    question.update(case)


def question_bank(high_local=False):
    items = json.loads((RELEASE / "dataset.json").read_text())["items"]
    bank = []
    ray_ids = {entry[0] for entry in RAYS}
    used_graphs = {r["graph_path"] for r in items if r["item_id"] in ray_ids}

    def add(row, kind, tool):
        bank.append(dict(question_id=row["item_id"], pair_id=row["pair_id"], condition_id=kind,
                         preview_edges=row.get("question_inputs", {}).get("edges", []) if kind == "C-107" else [],
                         tool_name=GUIDE[tool][0], guide=EXTRA_GUIDES.get(kind, GUIDE[tool][1]),
                         question_text=row["display_question"], answer=row["display_answer"],
                         answer_placeholder=row["answer_format"], answer_type="fill_in_the_blank",
                         choices=[], seed=row["diagram_seed"], num_regions=row["region_count"],
                         graph_path=row["graph_path"], structure_complexity=row["global_tier"]))

    if high_local:
        by_id = {row["item_id"]: row for row in items}
        for uid in HIGH_LOCAL_ITEMS:
            row = by_id[uid]
            if row["local_level"] != "upper":
                raise ValueError(f"{uid} is not an upper-local item.")
            add(row, row["condition_id"], row["condition_id"])
    for first, second in ([] if high_local else TOOL_CASES):
        for index, kind in enumerate((first, second)):
            rows = (r for r in items if r["condition_id"] == kind and r["graph_path"] not in used_graphs
                    and (kind != "C-092" or r["property_level"] == 3)
                    and (kind != "C-121" or r["item_id"] == "Dec12_006514")
                    and (kind != "C-043" or len(r["question_inputs"]["cut_edges"]) == 1 + index)
                    and (kind != "C-017" or not index or r["display_answer"] == "No"))
            ranked = sorted(rows, key=lambda r: (r["local_level"] != ("middle" if index else "lower"),
                            abs(r["region_count"] - (12 if index else 8)),
                            r["global_tier"] != ("complex" if index else "simple"), r["item_id"]))
            row = next(r for r in ranked if all("color_index" in region for region in
                       json.loads((RELEASE / r["graph_path"]).read_text())["regions"]))
            used_graphs.add(row["graph_path"])
            add(row, kind, first)
    vertex_cases = [q for q in bank if q["condition_id"] == "C-092"]
    positive_vertex_case(vertex_cases[-1], two_hits=high_local)
    for uid, which, region, direction, count in ([HIGH_LOAD_RAY] if high_local else RAYS):
        row = next(r for r in items if r["item_id"] == uid)
        add(row, "Ray practice", "Ray practice")
        bank[-1].update(question_id="practice-ray-" + uid, source_item_id=uid, pair_id=None,
            question_text=f"Start at the {which} vertex of region {region} and draw a ray straight {direction}. How many interior edges does the ray cross? Exclude edges incident to the start and the frame.",
            answer=str(count), answer_placeholder="Enter one whole number.")
    return bank


def released_map(question):
    graph = json.loads((RELEASE / question["graph_path"]).read_text())
    result = load(graph)
    if question["question_id"].startswith("practice-c092-") or any("color_index" not in r for r in graph["regions"]):
        import networkx as nx
        adjacency = nx.Graph()
        owners = {}
        for region in graph["regions"]:
            label, ids = region["label"], region["vertex_ids"]
            adjacency.add_node(label)
            for a, b in zip(ids, ids[1:] + ids[:1]):
                edge = tuple(sorted((a, b)))
                if edge in owners:
                    adjacency.add_edge(label, owners[edge])
                owners[edge] = label
        palette = nx.coloring.greedy_color(adjacency, strategy="saturation_largest_first")
        for region in graph["regions"]:
            region["color_index"] = 1 + palette[region["label"]]
    colors = {r["label"]: r["color_index"] for r in graph["regions"]}
    for face in result.faces:
        if face.bounded:
            face.color = colors[face.letter]
    return result


LIST_TYPES = {"C-013", "C-016", "C-034", "C-099", "C-107", "C-121"}


def answer_options(question):
    hint = question["answer_placeholder"]
    for pair in (("Yes", "No"), ("Clockwise", "Counterclockwise"),
                 ("Left", "Right"), ("Above", "Below")):
        if hint == f"Enter {pair[0]} or {pair[1]}.":
            return list(pair)
    return None


def input_hint(question):
    hint = question["answer_placeholder"]
    kind = question["condition_id"]
    if hint == "Enter one whole number.":
        return "Enter a whole number (e.g., 1 or 2)."
    if kind == "C-034":
        return "In each box, enter v1, v2 and v3 from closest to farthest, separated by commas or spaces (e.g., v3, v1, v2)."
    if kind in LIST_TYPES and hint != "List the region labels. Enter “None” if there are none.":
        hint += " Separate labels with commas or spaces."
    if kind == "C-107":
        hint += " Use e1 for e₁."
    return hint


def match_labels(kind, submitted, expected):
    import re
    def labels(text):
        text = text.lower().translate(str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789"))
        text = re.sub(r"([ve])_(?=\d)", r"\1", text)
        text = text.strip().removesuffix(".").removesuffix("。").rstrip()
        return re.split(r"(?:\s*(?:,|→|->)\s*|\s+)", text)
    actual, target = labels(submitted), labels(expected)
    return sorted(actual) == sorted(target) if kind == "C-099" else actual == target
# Review instructions are keyed by the operation the participant needs to perform.
REVIEW_GUIDES = [
    ("002", "Region count", "Choose Measure → region count, select FRAME, then run."),
    ("003", "Neighbors", "Select the named region. Choose Neighbors → Both."),
    ("005", "Region angle count", "Select the named region. Choose Measure → region angle count and click RUN."),
    ("011 072 073 074 108 115 116", "Boundary measurements", "For a union, merge its named regions first. For edge or interior-angle counts, use Measure → region edge count on each requested boundary. For longest-edge comparisons, use Length on the candidate sides."),
    ("006 079 080 081", "Neighbors at a vertex", "Locate the specified vertex, then run Neighbors on it to identify the regions meeting there. Inspect each region’s angle and apply the question’s exclusions. For a union, merge the named regions first. For a circular list, follow the stated start and direction."),
    ("009 012 059 101 102 121 122 123", "Neighbors", "For a union, merge its regions first. Select the region or union and run Neighbors with the contact type in the question. For a comparison, repeat on the second region. For a length ranking, sort the shared edges and report their neighboring region labels."),
    ("055", "Neighbor center distances", "Choose Neighbors → Both to identify all touching regions. In Measure → Distance, select the target region first, then its neighbors. Choose Region centers (centroids) and rank by distance."),
    ("048", "Distance to region centers", "Under Measure → Distance, select one reference vertex and the candidate regions. Run once for each reference vertex. The regions stay selected."),
    ("016 058", "Region centers", "Find the centers of the relevant regions. Compare their horizontal or vertical positions for a position ranking. For a distance comparison, measure from each reference vertex to those centers. If candidates are defined by contact, identify the neighbors first."),
    ("021 024 025 063 065 066 067", "Interior angles", "If the question defines a union, merge it first. Select Angle and inspect the angle inside the specified region at each named corner. Use Measure → angle to compare sizes. For a direction question, inspect the opening; for a boundary walk, follow the stated start and direction."),
    ("027", "Sort by distance", "Select the reference vertex first to label it v₁. Then select the candidate vertices in label order and run Sort → Distance from the first vertex."),
    ("028 030 032", "Vertices", "Select the named vertices in question order. For distances, measure from the reference vertex. For a position question, compare their coordinates on the diagram. For a cycle, use Cycle → Cycle orientation with the given sequence."),
    ("031 093 094 095", "Boundary vertices", "Merge the named regions if a union is specified. Trace the resulting boundary and mark the vertices that meet the question’s definition. Apply any frame restriction before counting or comparing."),
    ("056", "Boundary walk", "Select the region and its starting vertex. Choose Neighbors → Both, set the requested direction, and run."),
    ("098", "Boundary walk", "Select the region and its starting vertex. Choose Neighbors → Vertex only, set the requested direction, and run."),
    ("119", "Boundary walk", "Select the region and its starting vertex. Choose Neighbors → Shared edges only, set the requested direction, and run."),
    ("035 070 091", "Trace boundary", "Choose Cycle → Trace boundary, select the region and its start and end vertices, then choose the direction and requested output."),
    ("100 105 112", "Boundary walk", "Identify the named starting point or reference edge. Trace the specified boundary in the requested direction, recording only the edges, corners, or neighbors requested. Use Neighbors to check contacts and Length if the question compares edges."),
    ("036 050 057 099 113 120", "Extended lines", "Select the source edges and use Draw Line → extend edge in both directions. Run Intersect → Which regions does it pass through? for each line. Apply the question’s neighbor, count, or edge-count condition to those regions."),
    ("038", "Merge and inspect edges", "Identify the named edges. Merge the specified regions, then check whether those edges form one continuous straight side of the union."),
    ("039", "Edge positions", "Mark the reference edge and each candidate. Compare their positions using the whole finite edge, including both endpoints."),
    ("042 049", "Ray crossings", "Draw the ray from the named start in the stated direction. Use Intersect to list the regions along it. Apply the stopping or counting rule in the question; for largest area, compare the eligible regions with Measure → area."),
    ("044 045 046", "Region area", "Merge the specified regions if a union is requested. Use Measure → area for the candidates and compare their areas in the requested order."),
    ("060", "Neighbor counts", "For each candidate, choose Neighbors → Both and count each neighboring region once."),
    ("090 097", "Distance comparisons", "Identify the reference vertices and eligible candidates. Use Measure → Distance for point pairs or to compare one vertex with several edges. For a distance to the middle of an edge, choose Midpoint."),
    ("111", "Point-to-edge distances", "Select one reference vertex and the candidate edges. In Measure → Distance choose Closest point on the edge. Run once for each vertex, then compare the two distances for each edge."),
    ("118", "Distances to edge midpoints", "Use Neighbors to identify the regions sharing an edge with the target. Select the reference vertex and those shared edges. Run Measure → Distance with Midpoint selected. Match the closest midpoint to its neighboring region."),
    ("114", "Region edge counts", "Select the named regions, then choose Sort → By edge count."),
    ("104 109", "Length comparisons", "Use Measure → length on the named edges. For a distance defined by two vertices, use Measure → distance on that pair. Compare the resulting lengths."),
]


def sample_answer_balanced(rows, policy, rng):
    """Draw from one condition and candidate-count stratum of the released bank."""
    groups = {}
    for row in rows:
        label = row["answer"]
        if policy["group"] == "scan_result" and label not in ("Outside", "None"):
            label = "inside"
        if policy["group"] == "hit_count":
            count = 0 if label == "None" else len(label.split(","))
            label = str(count) if count < 3 else "3+"
        groups.setdefault(label, []).append(row)
    if policy["group"] == "hit_count":
        weights = {key: weight for key, weight in policy["weights"].items() if key in groups}
    elif policy["group"] == "scan_result":
        weights = policy["weights"]
    else:
        inputs = rows[0]["question_inputs"]
        if "distance_labels" in inputs:
            alternatives = inputs["distance_labels"]
        else:
            alternatives = [f"s{i + 2}" for i in range(len(inputs["extension_edges"]))]
        weights = dict.fromkeys(["e1", *alternatives], 1)
    if groups.keys() != weights.keys():
        raise ValueError(f"Missing or unexpected winning categories: {groups.keys() ^ weights.keys()}")
    winner = rng.choices(list(weights), weights=list(weights.values()), k=1)[0]
    return rng.choice(groups[winner])


def remaining_question_bank(include_reviewed=False, sample_seed=0):
    policies = json.loads((RELEASE / "answer_sampling.json").read_text())
    items = json.loads((RELEASE / "dataset.json").read_text())["items"]
    reviewed = {r["condition_id"] for r in items if r["item_id"] in HIGH_LOCAL_ITEMS}
    guides = {"C-" + code: (name, guide) for codes, name, guide in REVIEW_GUIDES for code in codes.split()}
    remaining = {r["condition_id"] for r in items} - reviewed
    if remaining != guides.keys():
        raise ValueError(f"Review guide coverage differs: {remaining ^ guides.keys()}")
    # These two released graphs fail the survey renderer’s native topology check.
    incompatible_graphs = {r["graph_path"] for r in items if r["item_id"] in {"Dec12_007958", "Dec12_007892"}}
    bank = []
    if include_reviewed:
        guides.update({kind: GUIDE[kind] for kind in reviewed})
    for kind in sorted(guides):
        def high_local(row):
            if include_reviewed and kind == "C-111":
                return row["property_level"] == 5 and row["display_answer"] in {"2", "3"}
            levels = row["local_complexity"]
            if levels["crossed"]:
                return levels["property_band"] == levels["feature_band"] == "upper"
            return row["local_level"] == "upper"

        rows = sorted((r for r in items if r["condition_id"] == kind and high_local(r) and r["graph_path"] not in incompatible_graphs),
                      key=lambda r: (r["item_id"] not in HIGH_LOCAL_ITEMS, r["global_tier"] != "complex", abs(r["region_count"] - 12), r["item_id"]))
        if include_reviewed and kind == "C-116":
            # Same count workload and answer as the previous review example,
            # with independent boundaries for the two region counts.
            rows.sort(key=lambda row: row["item_id"] != "Dec12_006992")
        if include_reviewed and kind == "C-055":
            rows = [r for r in rows if r["item_id"] == "Dec12_007684"]
        compatible = (r for r in rows if all("color_index" in region for region in
                      json.loads((RELEASE / r["graph_path"]).read_text())["regions"]))
        if kind in policies:
            row = sample_answer_balanced(list(compatible), policies[kind], random.Random(f"{sample_seed}:{kind}"))
        else:
            row = next(compatible)
        name, guide = guides[kind]
        bank.append(released_question(row, name, guide))
    return bank


def released_question(row, name, guide):
    kind = row["condition_id"]
    return dict(question_id=row["item_id"], pair_id=row["pair_id"], condition_id=kind,
                         tool_name=name, guide=guide, question_text=row["display_question"],
                         preview_edges=row["question_inputs"].get("edges", []) if kind == "C-107" else [],
                         answer=row["display_answer"], answer_placeholder=row["answer_format"],
                         answer_type="fill_in_the_blank", choices=[], seed=row["diagram_seed"],
                         num_regions=row["region_count"], graph_path=row["graph_path"],
                         structure_complexity=row["global_tier"])


def fixed_practice_bank():
    ordered_ids = json.loads((RELEASE / "practice_81.json").read_text())
    rows = json.loads((RELEASE / "dataset.json").read_text())["items"]
    by_id = {row["item_id"]: row for row in rows}
    guides = {"C-" + code: (name, hint) for codes, name, hint in REVIEW_GUIDES for code in codes.split()}
    guides.update(GUIDE)
    return [released_question(row, *guides[row["condition_id"]])
            for row in (by_id[item_id] for item_id in ordered_ids)]
