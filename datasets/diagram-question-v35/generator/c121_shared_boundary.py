"""Measure one connected straight interface per edge-neighbor."""
from collections import Counter, defaultdict
from math import dist


def straight_length(segments, points):
    adjacent = defaultdict(list)
    for a, b in segments:
        adjacent[a].append(b)
        adjacent[b].append(a)
    ends = [v for v, neighbors in adjacent.items() if len(neighbors) == 1]
    if len(ends) != 2 or any(len(ns) > 2 for ns in adjacent.values()):
        return None

    start, finish = ends
    length = dist(points[start], points[finish])
    if length == 0:
        return None
    # Traverse the chain. Its length equals the endpoint distance only if all
    # segments go forward along the same line. Check each vertex for collinearity.
    x, y = points[start]
    dx, dy = points[finish][0] - x, points[finish][1] - y
    previous, current, visited = None, start, 1
    projection = 0
    while current != finish:
        nxt = next(v for v in adjacent[current] if v != previous)
        vx, vy = points[nxt][0] - x, points[nxt][1] - y
        along = vx*dx + vy*dy
        if abs(vx*dy - vy*dx) > 1e-9*length or along <= projection:
            return None
        previous, current = current, nxt
        projection = along
        visited += 1
    return length if visited == len(adjacent) else None


def neighbor_lengths(face):
    segments = defaultdict(list)
    points = {}
    for edge in face.edges:
        neighbor = edge.reverse.leftFace
        if neighbor.bounded:
            a, b = edge.tail, edge.head
            segments[neighbor].append((a.num, b.num))
            points[a.num], points[b.num] = (a.p.x, a.p.y), (b.p.x, b.p.y)
    def full_sides(region):
        corners = list(dict.fromkeys(v.num for v in region.trueVertices))
        return {frozenset((a, b)) for a, b in zip(corners, corners[1:] + corners[:1])}

    target_sides = full_sides(face)
    lengths = {}
    for neighbor, edges in segments.items():
        length = straight_length(edges, points)
        if length is None:
            return None
        degree = Counter(v for edge in edges for v in edge)
        endpoints = frozenset(v for v, count in degree.items() if count == 1)
        if endpoints not in target_sides and endpoints not in full_sides(neighbor):
            return None
        lengths[neighbor] = length
    return lengths
