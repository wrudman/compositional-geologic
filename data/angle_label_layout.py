"""Place angle names near their arcs while keeping visible labels readable."""
import math


def draw_angle_labels(draw, arcs, occupied, size, font, stroke):
    def on_arc(arc, fraction, offset=0):
        x, y, radius, start, sweep, _ = arc
        theta = math.radians(start + fraction * sweep)
        return (round(x + (radius + offset) * math.cos(theta)),
                round(y + (radius + offset) * math.sin(theta)))

    for arc in arcs.values():
        samples = max(2, math.ceil(abs(math.radians(arc[4])) * arc[2] / (2 * stroke)))
        for i in range(samples + 1):
            x, y = on_arc(arc, i / samples)
            occupied.append((x-stroke, y-stroke, x+stroke, y+stroke))

    for label, arc in arcs.items():
        best = None
        for offset in (4*stroke, 8*stroke, 13*stroke, 18*stroke, 24*stroke, 32*stroke):
            for fraction in (.5, .35, .65, .2, .8):
                xy = on_arc(arc, fraction, offset)
                box = draw.textbbox(xy, label, anchor="mm", font=font, stroke_width=stroke)
                l, t, r, b = box
                if l < 0 or t < 0 or r >= size[0] or b >= size[1]:
                    continue
                overlap = sum(max(0, min(r+stroke, x2)-max(l-stroke, x1)) *
                              max(0, min(b+stroke, y2)-max(t-stroke, y1))
                              for x1, y1, x2, y2 in occupied)
                score = (overlap, offset, abs(fraction-.5))
                if best is None or score < best[0]:
                    best = score, xy, box, on_arc(arc, fraction)
        if best is None:
            continue
        _, xy, box, anchor = best
        tx = min(max(anchor[0], box[0]), box[2])
        ty = min(max(anchor[1], box[1]), box[3])
        if math.dist(anchor, (tx, ty)) > 3*stroke:
            draw.line([anchor, (tx, ty)], fill="white", width=stroke+2)
            draw.line([anchor, (tx, ty)], fill=arc[-1], width=max(1, stroke//2))
        draw.text(xy, label, fill=arc[-1], font=font, anchor="mm",
                  stroke_width=stroke, stroke_fill="white")
        occupied.append(box)
