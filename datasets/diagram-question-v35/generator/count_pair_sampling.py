"""Compare complete polygon sides, ignoring intermediate collinear junctions."""
def shared_side_count(first, second):
    def sides(ring):
        return {frozenset((a, b)) for a, b in zip(ring, ring[1:] + ring[:1])}
    return len(sides(first) & sides(second))


def add_boundary_bends(graph, offsets):
    """Subdivide both incidences of each chosen edge with the specified normal offsets."""
    from copy import deepcopy
    from math import hypot
    graph = deepcopy(graph)
    points = {v['id']: (v['x'], v['y']) for v in graph['vertices']}
    additions = {}
    next_id = max(points) + 1
    for a, b, deviations in offsets:
        ax, ay = points[a]
        dx, dy = points[b][0] - ax, points[b][1] - ay
        length = hypot(dx, dy)
        ids = []
        for i, deviation in enumerate(deviations, 1):
            t = i / (len(deviations) + 1)
            x = ax + dx*t - dy/length*deviation
            y = ay + dy*t + dx/length*deviation
            points[next_id] = (x, y)
            graph['vertices'].append(dict(id=next_id, x=x, y=y))
            ids.append(next_id)
            next_id += 1
        additions[a, b] = ids
        additions[b, a] = ids[::-1]
    for face in graph['regions']:
        ids = face['vertex_ids']
        ring = []
        for a, b in zip(ids, ids[1:] + ids[:1]):
            ring.append(a)
            ring.extend(additions.get((a,b), ()))
        face['vertex_ids'] = ring
        corners = []
        for i, v in enumerate(ring):
            a, b, c = (points[k] for k in (ring[i-1], v, ring[(i+1) % len(ring)]))
            if abs((b[0]-a[0])*(c[1]-b[1]) - (b[1]-a[1])*(c[0]-b[0])) > 1e-9:
                corners.append(v)
        face['corner_vertex_ids'] = corners
    return graph


def small_equal_pair(seed, region_count):
    """Two twelve-sided regions with separate frame pockets and a short shared path."""
    import random
    rng = random.Random(seed)
    if region_count not in (5, 6):
        raise ValueError("The frame-pocket layout requires five or six regions")
    shared = [(rng.uniform(.40, .58), 0)]
    shared_edges = 3 if region_count == 5 else 2
    for i in range(1, shared_edges):
        shared.append((.5 + (-1)**i * rng.uniform(.07, .13), i / shared_edges))
    shared.append((rng.uniform(.40, .58), 1))
    pockets = []
    def side(x, counts):
        line = [(x, 0)]
        for j, bends in enumerate(counts):
            bottom = (j + rng.uniform(.07, .16)) / len(counts)
            top = (j + rng.uniform(.84, .94)) / len(counts)
            path = [(x, bottom)]
            for i in range(bends):
                depth = rng.uniform(.14, .20) if i % 2 == 0 else rng.uniform(.065, .09)
                path.append((depth if x == 0 else 1-depth,
                             bottom + (top-bottom)*(i+1)/(bends+1)))
            path.append((x, top))
            pockets.append(path)
            line.extend(path)
        return line + [(x, 1)]
    left = side(0, [4] if region_count == 5 else [1, 2])
    right = side(1, [1, 1] if region_count == 5 else [2, 1])
    regions = [shared + left[::-1], right + shared[::-1]] + pockets
    labels = list('ABCDEFGHIJKLMNOPQRSTUVWXYZ'[:region_count])
    rng.shuffle(labels)
    turns = rng.randrange(4)
    points, ids, faces = [], {}, []
    for j, ring in enumerate(regions):
        if sum(x*v-y*u for (x,y),(u,v) in zip(ring,ring[1:]+ring[:1])) < 0:
            ring = ring[::-1]
        vertices = []
        for x,y in ring:
            for _ in range(turns):
                x,y = 1-y,x
            if (x,y) not in ids:
                ids[x,y] = len(points)
                points.append(dict(id=len(points), x=x, y=y))
            vertices.append(ids[x,y])
        faces.append(dict(label=labels[j], vertex_ids=vertices, corner_vertex_ids=vertices.copy(),
                          color_index=[1,2,3,4,3,4][j]))
    return dict(bounds=[1,1], coordinate_system='origin_bottom_left', vertices=points,
                regions=faces, generation_trace=[dict(constructor='frame_pockets', seed=seed)])
