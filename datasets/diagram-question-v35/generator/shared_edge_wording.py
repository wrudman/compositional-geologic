"""Describe target edges using the same candidate sets as Find Edge."""
import re
from collections import defaultdict
from itertools import pairwise


def endpoints(segments):
    return frozenset((segments[0][0], segments[-1][1]))


def runs(ring, corners):
    starts = [i for i, vertex in enumerate(ring) if vertex in corners]
    for i, j in zip(starts, starts[1:] + starts[:1]):
        vertices = ring[i:j + 1] if i < j else ring[i:] + ring[:j + 1]
        yield list(pairwise(vertices))


def edge_locators(graph):
    """Index valid locators by endpoints, including whole edges with several neighbors."""
    points = {v['id']: (v['x'], v['y']) for v in graph['vertices']}
    rings = {r['label']: r['vertex_ids'] for r in graph['regions']}
    corners = {r['label']: set(r['corner_vertex_ids']) for r in graph['regions']}
    across = {(a, b): label for label, ring in rings.items()
              for a, b in zip(ring, ring[1:] + ring[:1])}
    pairs, groups, frames = defaultdict(list), defaultdict(list), defaultdict(list)
    for owner, ring in rings.items():
        neighbors = {across.get((b, a)) for a, b in zip(ring, ring[1:] + ring[:1])}
        for neighbor in sorted(n for n in neighbors if n and owner < n):
            for run in runs(ring, corners[owner] | corners[neighbor]):
                if all(across.get((b, a)) == neighbor for a, b in run):
                    pairs[owner, neighbor].append(endpoints(run))
        for run in runs(ring, corners[owner]):
            ends = endpoints(run)
            others = {across.get((b, a)) for a, b in run}
            if others == {None}:
                for axis, value, side in ((0, 0, 'left'), (0, 1, 'right'), (1, 0, 'bottom'), (1, 1, 'top')):
                    if all(abs(points[v][axis] - value) < 1e-9 for v in ends):
                        frames[owner, side].append(ends)
            elif None not in others and len(others) > 1:
                groups[tuple(sorted({owner, *others}))].append((owner, ends))
    index = {}
    for labels, entries in groups.items():
        if len({end for _, end in entries}) == 1:
            owner, end = entries[0]
            others = [n for n in labels if n != owner]
            index[end] = ('the edge of ' + owner + ' that borders ' + ', '.join(others),
                          dict(objs=[owner, *others]))
    for (owner, neighbor), candidates in pairs.items():
        if len(candidates) == 1:
            choices = [('', candidates[0])]
        elif len(candidates) == 2:
            for axis, low, high in ((0, 'left', 'right'), (1, 'lower', 'upper')):
                spans = sorted((min(points[v][axis] for v in edge), max(points[v][axis] for v in edge), i)
                               for i, edge in enumerate(candidates))
                a, b = spans
                if a[1] <= b[0] + 1e-9 and a[0] < b[0] - 1e-9 and a[1] < b[1] - 1e-9:
                    choices = [(low, candidates[a[2]]), (high, candidates[b[2]])]
                    break
            else:
                continue
        else:
            continue
        for position, end in choices:
            args = dict(objs=[owner, neighbor])
            if position:
                args['position'] = position
            index[end] = (f"the {position + ' ' if position else ''}edge shared by regions {owner} and {neighbor}", args)
    for (owner, side), candidates in frames.items():
        if len(candidates) == 1:
            index[candidates[0]] = (f'the edge of region {owner} on the {side} side of the frame',
                                    dict(objs=[owner], frame_side=side))
    return index


DECLARATION = re.compile(r'(\be([0-9₀-₉]+) be )the [^.\n]+?(?=, and let |[.\n]|$)', re.I)


def target_edges(item):
    inputs = item['question_inputs']
    if 'reference_edge' in inputs:
        return [inputs['reference_edge'], *inputs['extension_edges']]
    if 'source_edge' in inputs:
        return [inputs['source_edge']]
    return inputs.get('edges', inputs.get('cut_edges', []))


def clarify_shared_edges(item, graph):
    pairs = target_edges(item)
    if not pairs or not DECLARATION.search(item['question']):
        return
    index = edge_locators(graph)
    for field in ('question', 'display_question'):
        if field not in item:
            continue
        offset = 0 if re.search(r'\be[0₀] be ', item[field]) else 1
        def rewrite(match):
            number = int(match[2].translate(str.maketrans('₀₁₂₃₄₅₆₇₈₉', '0123456789')))
            target = frozenset(pairs[number - offset])
            if target not in index:
                raise ValueError(f'No unambiguous Find Edge locator for {sorted(target)}')
            return match[1] + index[target][0]
        item[field] = DECLARATION.sub(rewrite, item[field])
