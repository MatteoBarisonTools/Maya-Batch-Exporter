"""FBX export via Maya's bundled fbxmaya plugin.

We reset the plugin's export state (FBXResetExport) on every call and then set
only the options we manage, so an export never inherits whatever the artist
last picked in the native Export dialog.
"""

from .base import FormatAdapter


def _cmds():
    from maya import cmds
    return cmds


def _mel():
    from maya import mel
    return mel


def _mel_bool(value):
    return "true" if value else "false"


class FbxFormat(FormatAdapter):
    ext = "fbx"
    label = "FBX"

    def option_defaults(self):
        return {
            "smoothing_groups": True,
            "tangents": True,        # tangents & binormals; games want these
            "smooth_mesh": False,    # export the base mesh, not smooth preview
            "triangulate": False,    # off here; core.cleanup can triangulate
            "up_axis": "y",          # "y" for games, "z" otherwise
            "file_version": "FBX202000",
            "ascii": False,
            "embed_textures": False,
            "animation": False,      # static mesh by default
            "bake_animation": False,
        }

    def export(self, nodes, filepath, options):
        cmds = _cmds()
        mel = _mel()

        if not cmds.pluginInfo("fbxmaya", query=True, loaded=True):
            cmds.loadPlugin("fbxmaya", quiet=True)

        opt = dict(self.option_defaults())
        opt.update(options.get("fbx", {}))

        # FBX's MEL commands want forward slashes on every platform, Windows too.
        fbx_path = filepath.replace("\\", "/")

        mel.eval("FBXResetExport")
        mel.eval("FBXExportSmoothingGroups -v " + _mel_bool(opt["smoothing_groups"]))
        mel.eval("FBXExportTangents -v " + _mel_bool(opt["tangents"]))
        mel.eval("FBXExportSmoothMesh -v " + _mel_bool(opt["smooth_mesh"]))
        mel.eval("FBXExportTriangulate -v " + _mel_bool(opt["triangulate"]))
        mel.eval("FBXExportEmbeddedTextures -v " + _mel_bool(opt["embed_textures"]))
        mel.eval("FBXExportInAscii -v " + _mel_bool(opt["ascii"]))
        mel.eval("FBXExportUpAxis " + ("z" if opt["up_axis"] == "z" else "y"))
        mel.eval('FBXExportFileVersion -v "{}"'.format(opt["file_version"]))
        mel.eval("FBXExportBakeComplexAnimation -v " + _mel_bool(opt["bake_animation"]))
        if not opt["animation"]:
            mel.eval("FBXExportAnimationOnly -v false")

        # A mesh export doesn't want these by default.
        for cmd in ("FBXExportCameras -v false",
                    "FBXExportLights -v false",
                    "FBXExportConstraints -v false",
                    "FBXExportInputConnections -v false"):
            mel.eval(cmd)

        cmds.select(nodes, replace=True)
        mel.eval('FBXExport -f "{}" -s'.format(fbx_path))  # -s: selected only
        return True
