"""Survey union management; all updates preserve undo snapshots."""
import tools_human as tools


def vertex_inside_union(vertex, consumed):
    faces = getattr(vertex, "faces", ())
    if not faces or not consumed:
        return False
    owner = consumed.get(id(faces[0]))
    return owner is not None and all(consumed.get(id(face)) is owner for face in faces)


def visible_annotations(annotations, consumed, live_faces):
    visible_faces = {id(face) for face in live_faces}
    return [mark for mark in annotations
            if not (mark["kind"] == "point" and vertex_inside_union(mark.get("obj"), consumed))
            and not (mark["kind"] == "angle" and id(mark["face"]) not in visible_faces)]


def selected_unions(regions, unions):
    return [u for u in unions if any(r is u["face"] for r in regions)]


def merge_sources(regions, unions):
    existing = next(iter(selected_unions(regions, unions)), None)
    sources = []
    for region in regions:
        # Older sessions may lack source_faces on the union object.
        if existing and region is existing["face"]:
            sources.extend(existing["pair"])
        else:
            sources.append(region)
    return tuple(sources)


def merge_selection_error(regions, unions):
    if len(regions) < 2:
        return "Select two or more regions connected through shared edges."
    if len(selected_unions(regions, unions)) > 1:
        return "Select one union and the regions to add."
    if any(r is source for r in regions for u in unions for source in u["pair"]):
        return "Select the merged region or clear it to use its source regions."
    try:
        # Read-only validation also rejects holes/pinches before RUN is enabled.
        tools.merge(*merge_sources(regions, unions))
    except ValueError as error:
        if "one connected group" in str(error):
            return "The selected regions are not connected by shared edges."
        return str(error)
    return ""


def prepare_merge(regions, unions):
    error = merge_selection_error(regions, unions)
    if error:
        raise ValueError(error)
    existing = next(iter(selected_unions(regions, unions)), None)
    sources = merge_sources(regions, unions)
    face = tools.merge(*sources)
    return face, tuple(sources), existing


def replace_union(state, record, existing):
    """Replace, never mutate, records referenced by shallow undo snapshots."""
    if existing:
        old_face = existing["face"]
        state["annotations"] = [
            {**annotation, "obj": record["face"]}
            if annotation.get("obj") is old_face else annotation
            for annotation in state["annotations"]
        ]
    state["unions"] = ([record if u is existing else u for u in state["unions"]]
                       if existing else [*state["unions"], record])
    state["union_consumed"] = [face for u in state["unions"] for face in u["pair"]]
