# Diagram–question dataset

This release contains 8,176 unique diagrams and their questions across 80 question types. The 4,088 pairs each contain one simple and one complex diagram with the same region count, question type and local workload. Region counts range from 5 to 20. The complex target is 2.5 times the region count (within one internal vertex), with at least ceil(0.75 × region count) more internal vertices than the paired simple diagram.

## Start a vision-model run

Run the following commands from this directory. Reading the dataset and exporting prompts requires only Python's standard library.

```sh
python3 examples/export_model_inputs.py --limit 12 > /tmp/diagram-smoke.jsonl
python3 examples/export_model_inputs.py > /tmp/diagram-inputs.jsonl
```

Each JSONL row contains an item ID, a prompt with the participant-facing question and answer instructions, and a PNG path relative to this directory. For each row, load the PNG bytes and supply the image and prompt to your chosen **vision-capable** Qwen or OpenAI model. A local path in a text prompt alone will not supply the image. Keep the item ID alongside the model name, run settings and raw response. Join predictions to the answer key by item ID after inference. The exporter uses no API credentials and sends no requests. For a tool-assisted run, initialize the tools with the corresponding graph and record that evaluation condition separately.

## Data fields

Read the `items` array in [dataset.json](dataset.json). Each item includes:

| Field | Use |
| --- | --- |
| `item_id`, `condition_id` | Unique instance and question type |
| `display_question`, `answer_format` | Prompt and response instructions |
| `answer`, `display_answer` | Stored answer and its participant-facing representation |
| `graph_path`, `diagram_path`, `file_sha256` | Labeled polygon coordinates, rendered PNG and their digests |
| `local_complexity`, `global_complexity` | Workload, region count, internal vertices and bends |
| `pair_id`, `paired_item_id` | Matched simple/complex setting and partner |
| `diagram_seed`, `render_seed`, `source_provenance` | Native construction seed, rendering seed and historical recipe or parent information |
| `question_inputs`, `evidence`, `checks` | Task parameters and answer-validation evidence for analysis |

Coordinates use a bottom-left origin. Some historical provenance fields retain original build paths. Runtime assets use relative paths, and `replay_inputs/` resolves archived construction inputs. Use item IDs for joins because different constructors can reuse the same numerical seed.

## Reproduce an item from its seeds

The reference environment is Python 3.14.6 on macOS ARM64. Use a virtual environment with the versions in [requirements.txt](requirements.txt) for geometry, rendering and the tools.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python examples/replay_geometry.py Dec12_003231
python render_replay/render_item.py Dec12_003231 --output /tmp/Dec12_003231.png
```

The first command after installation looks up the item's historical constructor, parameters, diagram seed and required parent or decision records. It compares the regenerated polygons and region labels with the released graph. For some historical constructors the checker retries in recorded batch order. The second command reads the released geometry, applies the render seed and writes the PNG to a **new** output file only if its SHA-256 matches. For this example the diagram seed is 202612990 and the render seed is 203531263. Byte-identical rendering depends on the font and graphics environment. The reference Arial Bold font fingerprint is in [render_replay/environment.json](render_replay/environment.json). The distributed PNGs can be used directly on any platform.

[Geometry replay coverage](isolated_geometry_coverage.json) lists the verification source for each item. [PNG replay results](png_replay_full.json) record the image checks. Historical source snapshots, native recipes and parent inputs are included. The baseline generator alone does not reproduce the final selection in a single random run.

## Generate candidates and use the tools

The baseline collection and selection entry point is `generator/generate_full_dataset_Dec12.py`. Inspect its plan in a writable checkout:

```sh
mkdir -p generator/outputs
python generator/generate_full_dataset_Dec12.py --plan-only
```

The baseline planning output uses the initial exclusions. [plan.json](plan.json) preserves the design, and [availability_proofs.json](availability_proofs.json) documents all 374 final exclusions from 8,550 planned slots. `generator_revisions/` preserves the versioned sources used during collection. The family-specific replay directories preserve later task-directed constructors.

[tools/tools_human.py](tools/tools_human.py) implements the seven participant-facing operations: find, neighbors, draw, intersect, merge, measure and sort. [tools/check_neighbors.py](tools/check_neighbors.py) demonstrates loading a graph, initializing the tool state and recomputing the edge-neighbor answer. To run this check:

```sh
python tools/check_neighbors.py
```

## Quality checks

[Coordinate validation](coordinate_validation/report.json) records 73,247 checks across all 80 question types and documents their scope. [Answer-quota results](answer_quota_capacity_audit.json) report the actual distribution under the design constraints. [Layout review](layout_review.html) identifies 63 complete pairs with visually similar coarse layouts. The structural labels are design conditions. Human judgments of difficulty remain a separate measurement.

The historical selection report retains its original release flag and initial exclusion count. The final availability ledger accounts for every unfilled slot. The historical validator also flagged reuse of numerical seeds. The subsequent geometry audit verified 8,176 distinct physical diagrams. Open [batch_report.html](batch_report.html) locally after downloading the repository to review the selection.
