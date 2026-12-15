"""Recompute all C-012 answers using the participant-facing edge-neighbor operation."""
import json
from pathlib import Path
from unittest.mock import patch

import Graph
import tools_human
from load_native_graph_Dec04 import load


def main():
    dataset = Path(__file__).resolve().parents[1]
    items = json.loads((dataset / "dataset.json").read_text())["items"]
    count = 0
    for item in items:
        if item["condition_id"] != "C-012":
            continue
        graph = json.loads((dataset / item["graph_path"]).read_text())
        with patch.object(Graph, "smallDist", 0.04):
            diagram = load(graph)
        tools_human.setup(diagram)
        target = item["question_inputs"]["target_region"]
        face = next(face for face in diagram.faces if face.bounded and face.letter == target)
        neighbors = tools_human.neighbors(face, kind="edge")
        actual = {face.letter for face in neighbors}
        expected = set() if item["answer"] == "None" else set(item["answer"].split(", "))
        if actual != expected:
            raise ValueError(f"{item['item_id']}: expected {expected}, computed {actual}")
        count += 1
    if not count:
        raise ValueError("No C-012 items were found")
    print(f"Verified {count} C-012 edge-neighbor answers.")


if __name__ == "__main__":
    main()
