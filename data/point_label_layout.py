"""Position survey point labels around crowded vertices."""
import math


def point_label_positions(draw, markers, size, font, stroke, radius):
    """Place names around their markers, reserving space for every marker first."""
    occupied = [(x-radius, y-radius, x+radius, y+radius) for (x, y), _ in markers]
    occupied.extend(box for _, box in getattr(draw, '_edge_label_boxes', {}).values())
    for (x, y), name in markers:
        if not name:
            continue
        left, top, right, bottom = draw.textbbox((0, 0), name, font=font,
                                                anchor='mm', stroke_width=stroke)
        best = None
        for gap in (stroke, radius, 2*radius):
            for dx, dy in ((1,-1), (-1,-1), (1,1), (-1,1), (1,0), (-1,0), (0,-1), (0,1)):
                cx = round(x + dx * (radius + gap + (right-left)/2))
                cy = round(y + dy * (radius + gap + (bottom-top)/2))
                cx = min(max(cx, -left), size[0]-1-right)
                cy = min(max(cy, -top), size[1]-1-bottom)
                box = (cx+left, cy+top, cx+right, cy+bottom)
                overlap = sum(max(0, min(box[2]+stroke, r)-max(box[0]-stroke, l)) *
                              max(0, min(box[3]+stroke, b)-max(box[1]-stroke, t))
                              for l, t, r, b in occupied)
                distance = math.hypot(cx-x, cy-y)
                ambiguous = any(math.hypot(cx-u, cy-v) < distance
                                for (u, v), _ in markers if (u, v) != (x, y))
                score = (overlap, ambiguous, gap)
                if best is None or score < best[0]:
                    best = (score, (cx, cy), box)
        occupied.append(best[2])
        yield name, best[1]
