# PNG replay

From the dataset folder, run `python3 -I render_replay/verify.py . --all`. The checker reads each stored graph and render seed, renders in a temporary directory, and compares the resulting PNG digest with the selected record. The final report is written to `png_replay_full.json`.

The renderer uses a platform font. See `environment.json` for the reference font fingerprint and Python package versions. A different font can change label placement and PNG bytes. This check starts from saved geometry. Reconstructing geometry from diagram seeds is a separate check.
