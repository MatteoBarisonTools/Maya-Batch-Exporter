"""Non-destructive prep: work on a copy so the live scene is never touched."""


def _cmds():
    from maya import cmds
    return cmds


def prepare(nodes, ops, rename_to=None):
    """Duplicate `nodes`, apply the cleanup `ops` to the copies, return them.

    Returns (export_nodes, cleanup_fn). Call cleanup_fn() in a finally to delete
    the duplicates once the export is done.

    `rename_to`, for a single-root item, renames the copy so the exported node
    matches the output file (Maya would otherwise add a "1" suffix). It's unique
    against the still-present original, so there's no name clash.
    """
    cmds = _cmds()
    ops = ops or {}

    dups = cmds.duplicate(nodes, returnRootsOnly=True, renameChildren=True) or []

    # Move copies to the world so a parent's transform doesn't skew move/freeze.
    world_dups = []
    for dup in dups:
        if cmds.listRelatives(dup, parent=True, fullPath=True):
            dup = cmds.parent(dup, world=True)[0]
        world_dups.append(dup)
    dups = cmds.ls(world_dups, long=True)

    if rename_to and len(dups) == 1:
        dups = cmds.ls(cmds.rename(dups[0], rename_to), long=True)

    def cleanup_fn():
        try:
            cmds.delete(dups)
        except Exception:
            pass

    try:
        if ops.get("delete_history"):
            cmds.delete(dups, constructionHistory=True)
        if ops.get("center_pivot"):
            cmds.xform(dups, centerPivots=True)
        if ops.get("move_to_origin"):
            for dup in dups:
                cmds.xform(dup, worldSpace=True, translation=(0, 0, 0))
        if ops.get("freeze"):
            cmds.makeIdentity(dups, apply=True, translate=1, rotate=1, scale=1,
                              normal=0)
        if ops.get("triangulate"):
            for dup in dups:
                if cmds.listRelatives(dup, allDescendents=True, type="mesh",
                                      fullPath=True):
                    cmds.polyTriangulate(dup, constructionHistory=False)
    except Exception:
        cleanup_fn()  # don't leave orphan duplicates if an op fails
        raise

    return dups, cleanup_fn
