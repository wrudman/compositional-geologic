"""Describe whole C-106 region edges from the released polygon boundaries."""


def edge_descriptions(graph, inputs):
    from shared_edge_wording import edge_locators
    lookup = edge_locators(graph)
    pairs = [inputs["reference_edge"], *inputs["extension_edges"]]
    try:
        return [lookup[frozenset(pair)][0] for pair in pairs]
    except KeyError as error:
        raise ValueError("Choose another edge with a clear Find Edge description.") from error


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
