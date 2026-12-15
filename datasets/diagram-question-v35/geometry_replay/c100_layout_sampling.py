"""Layout diversity preferences for shared-vertex height ordering."""
POLICY='Prefer varied C-100 layouts: include contact vertices on different sides of the target and irregular region shapes, rather than repeatedly using a one-sided regular fan or a central polygon surrounded by grid cells. Mix native random straight/path maps with distinct-contact constructions; rotate alone is not a different topology. Record the source family and avoid filling the preview with one construction. Keep unique contact vertices, 8% vertical separation, fixed top-to-bottom ordering and existing workload bounds.'
def describe(points,center_x):
 xs=[p[0] for p in points]
 left=any(x<center_x-.04 for x in xs);right=any(x>center_x+.04 for x in xs)
 return {'contact_sides':'both' if left and right else 'left' if left else 'right' if right else 'central','horizontal_spread':max(xs)-min(xs) if xs else 0}
