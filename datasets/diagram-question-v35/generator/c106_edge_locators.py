"""Describe whole C-106 region edges from the released polygon boundaries."""
from collections import defaultdict


def edge_descriptions(graph, inputs):
    owner = inputs["target_region"]
    opposite = defaultdict(list)
    points = {v["id"]: (v["x"], v["y"]) for v in graph["vertices"]}
    for region in graph["regions"]:
        ring = region["vertex_ids"]
        if region["label"] == owner:
            boundary = ring
            corners = region["corner_vertex_ids"]
        else:
            for a, b in zip(ring, ring[1:] + ring[:1]):
                opposite[frozenset((a, b))].append(region["label"])
    edges = {}
    for a, b in zip(corners, corners[1:] + corners[:1]):
        i = boundary.index(a)
        neighbors = set()
        while boundary[i] != b:
            j = (i + 1) % len(boundary)
            neighbors.update(opposite[frozenset((boundary[i], boundary[j]))])
            i = j
        if not neighbors:
            side = next(name for axis, value, name in [(0, 0, "left"), (0, 1, "right"), (1, 0, "bottom"), (1, 1, "top")]
                        if all(abs(points[v][axis] - value) < 1e-9 for v in (a, b)))
            relation = f"of region {owner} on the {side} side of the frame"
        elif len(neighbors) == 1:
            relation = f"shared by regions {owner} and {next(iter(neighbors))}"
        else:
            labels = sorted(neighbors)
            joined = ", ".join(labels[:-1]) + " and " + labels[-1]
            relation = f"of region {owner} that borders regions {joined}"
        edges[frozenset((a, b))] = relation

    descriptions = []
    for pair in [inputs["reference_edge"], *inputs["extension_edges"]]:
        key = frozenset(pair)
        relation = edges[key]
        peers = [edge for edge in edges if edges[edge] == relation]
        qualifier = ""
        if len(peers) > 1:
            for axis, low, high in [(0, "left", "right"), (1, "lower", "upper")]:
                spans = sorted((min(points[v][axis] for v in e), max(points[v][axis] for v in e), e) for e in peers)
                if len(peers) == 2 and spans[0][1] <= spans[1][0] + 1e-9:
                    qualifier = (low if spans[0][2] == key else high) + " "
                    break
            else:
                # Rank only edges with identical neighbors, along their clearest axis.
                def midpoint(edge, axis):
                    return sum(points[v][axis] for v in edge) / 2
                def gap(axis):
                    values = sorted(midpoint(e, axis) for e in peers)
                    return min(b - a for a, b in zip(values, values[1:]))
                axis = max((0, 1), key=gap)
                if gap(axis) <= 1e-8:
                    raise ValueError("Indistinguishable midpoint coordinates")
                ordered = sorted(peers, key=lambda e: midpoint(e, axis))
                rank = ordered.index(key)
                direction = "left" if axis == 0 else "bottom"
                ordinal = ["first", "second", "third", "fourth", "fifth", "sixth"][rank]
                descriptions.append(f"the {ordinal} edge from the {direction} among the edges {relation}, comparing their midpoints")
                continue
        descriptions.append(f"the {qualifier}edge {relation}")
    return descriptions


def clockwise_extensions(item, graph, start):
    """Walk the owner's corner cycle clockwise, anchored at the reference edge."""
    inputs = item["question_inputs"]
    region = next(r for r in graph["regions"] if r["label"] == inputs["target_region"])
    ring = region["corner_vertex_ids"]
    points = {v["id"]: (v["x"], v["y"]) for v in graph["vertices"]}
    pairs = list(zip(ring, ring[1:] + ring[:1]))
    signed_area = sum(points[a][0] * points[b][1] - points[b][0] * points[a][1] for a, b in pairs)
    if signed_area > 0:  # Native coordinates have their origin at bottom left.
        pairs.reverse()
    ranks = {frozenset(pair): i for i, pair in enumerate(pairs)}
    anchor = ranks[frozenset(inputs["reference_edge"])]
    edges = inputs["extension_edges"]
    order = sorted(range(len(edges)), key=lambda i: (ranks[frozenset(edges[i])] - anchor) % len(ring))
    inputs["extension_edges"] = [edges[i] for i in order]
    evidence = item["evidence"]
    lengths = evidence["lengths"]
    evidence["lengths"] = [lengths[0], *(lengths[i + 1] for i in order)]
    if "added_segment_records" in evidence:
        records = evidence["added_segment_records"]
        evidence["added_segment_records"] = [records[i] for i in order]
    winner = max(range(len(lengths)), key=evidence["lengths"].__getitem__)
    answer = f"e{start}" if winner == 0 else f"s{start + winner}"
    item["answer"] = answer
    if "display_answer" in item:
        item["display_answer"] = answer.translate(str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉"))


def apply_edge_descriptions(item, graph):
    """Replace the definition block and preserve the released comparison operation."""
    start = 0 if "e0" in item["question"].split("Extend ")[0].split() else 1
    clockwise_extensions(item, graph, start)
    descriptions = edge_descriptions(graph, item["question_inputs"])
    for field in ("question", "display_question"):
        if field not in item:
            continue
        definitions = []
        for i, description in enumerate(descriptions, start):
            label = str(i)
            if field == "display_question":
                label = label.translate(str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉"))
            definitions.append(f"Let e{label} be {description}.")
        operation = item[field][item[field].index("Extend "):]
        item[field] = " ".join([*definitions, operation])
