"""Resolve a (scope, granularity) pair into a list of export "items".

An item is a plain dict: {"name": <base name>, "nodes": [<dag paths>]}.
Everything downstream speaks only in items, so it never has to know how the
selection was resolved.
"""


def _cmds():
    from maya import cmds
    return cmds


def _short(node):
    """Full dag path -> bare node name, namespace stripped."""
    return node.split("|")[-1].split(":")[-1]


def _dedupe(seq):
    seen, out = set(), []
    for x in seq:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


def _mesh_transforms(roots):
    """Transforms carrying a mesh shape, at or under the given roots."""
    cmds = _cmds()
    out = []
    for root in roots:
        shapes = cmds.listRelatives(root, allDescendents=True, type="mesh",
                                    fullPath=True) or []
        shapes += cmds.listRelatives(root, shapes=True, type="mesh",
                                     fullPath=True) or []
        for shape in set(shapes):
            parent = cmds.listRelatives(shape, parent=True, fullPath=True)
            if parent:
                out.append(parent[0])
    return _dedupe(out)


def _roots_for_scope(scope):
    cmds = _cmds()
    if scope == "selected":
        return cmds.ls(selection=True, long=True, type="transform") or []
    if scope == "scene":
        parents = []
        for mesh in cmds.ls(type="mesh", long=True, noIntermediate=True) or []:
            parent = cmds.listRelatives(mesh, parent=True, fullPath=True)
            if parent:
                parents.append(parent[0])
        return _dedupe(parents)
    if scope == "top_level_groups":
        assemblies = cmds.ls(assemblies=True, long=True) or []
        default_cams = set(cmds.ls("persp", "top", "front", "side", long=True) or [])
        return [a for a in assemblies if a not in default_cams]
    return []


def _collect_sets():
    """One item per user object set (Maya's default sets are skipped)."""
    cmds = _cmds()
    items = []
    for node_set in cmds.ls(sets=True) or []:
        if node_set in ("defaultLightSet", "defaultObjectSet"):
            continue
        members = cmds.ls(cmds.sets(node_set, query=True) or [],
                          long=True, type="transform") or []
        if members:
            items.append({"name": _short(node_set), "nodes": members})
    return items


def collect(scope="selected", granularity="per_object"):
    if granularity == "per_set":
        return _collect_sets()

    roots = _roots_for_scope(scope)
    if not roots:
        return []

    if granularity == "all_in_one":
        return [{"name": "export", "nodes": roots}]

    if granularity == "per_object":
        # Expand groups down to their individual mesh transforms.
        return [{"name": _short(m), "nodes": [m]} for m in _mesh_transforms(roots)]

    # per_hierarchy: keep each root whole; its children ride along at export.
    return [{"name": _short(r), "nodes": [r]} for r in roots]
