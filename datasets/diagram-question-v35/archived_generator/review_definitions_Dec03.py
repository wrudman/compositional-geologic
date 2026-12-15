"""Shared participant definitions, separate from question prompts."""
CONVEXITY='A region is convex if every straight segment joining two points in the region lies entirely within the region.'
def definitions_html():
 return '<details id="definitions" open><summary>Definitions</summary><p><b>Convexity:</b> '+CONVEXITY+'</p></details>'
