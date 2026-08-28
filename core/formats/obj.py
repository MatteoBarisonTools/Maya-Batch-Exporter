"""OBJ export via Maya's bundled objExport plugin.

OBJ is static geometry only, so cleanup ops like move-to-origin end up baked
into the exported vertex positions. A .mtl is written alongside when materials
are on.
"""

from .base import FormatAdapter


def _cmds():
    from maya import cmds
    return cmds


class ObjFormat(FormatAdapter):
    ext = "obj"
    label = "OBJ"

    def option_defaults(self):
        return {
            "groups": True,
            "point_groups": True,
            "materials": True,
            "smoothing": True,
            "normals": True,
        }

    def export(self, nodes, filepath, options):
        cmds = _cmds()
        if not cmds.pluginInfo("objExport", query=True, loaded=True):
            cmds.loadPlugin("objExport", quiet=True)

        o = dict(self.option_defaults())
        o.update(options.get("obj", {}))
        opt_str = "groups={};ptgroups={};materials={};smoothing={};normals={}".format(
            int(o["groups"]), int(o["point_groups"]), int(o["materials"]),
            int(o["smoothing"]), int(o["normals"]))

        cmds.select(nodes, replace=True)
        cmds.file(filepath.replace("\\", "/"), force=True, type="OBJexport",
                  exportSelected=True, options=opt_str, preserveReferences=False)
        return True
