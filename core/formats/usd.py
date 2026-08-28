"""USD export via the MayaUSD plugin (mayaUsdPlugin).

`ext` stays "usd"; default_format picks the encoding a .usd container resolves
to (binary usdc or ascii usda).
"""

from .base import FormatAdapter


def _cmds():
    from maya import cmds
    return cmds


class UsdFormat(FormatAdapter):
    ext = "usd"
    label = "USD"

    def option_defaults(self):
        return {
            "default_format": "usdc",     # "usdc" (binary) or "usda" (ascii)
            "export_uvs": True,
            "export_color_sets": True,
            "export_display_color": True,
            "anim": False,                # static by default
            "start": None,
            "end": None,
        }

    def export(self, nodes, filepath, options):
        cmds = _cmds()
        if not cmds.pluginInfo("mayaUsdPlugin", query=True, loaded=True):
            cmds.loadPlugin("mayaUsdPlugin", quiet=True)

        o = dict(self.option_defaults())
        o.update(options.get("usd", {}))

        kwargs = dict(
            file=filepath.replace("\\", "/"),
            selection=True,
            defaultUSDFormat=o["default_format"],
            exportUVs=o["export_uvs"],
            exportColorSets=o["export_color_sets"],
            exportDisplayColor=o["export_display_color"],
        )
        if o["anim"]:
            start = o["start"] if o["start"] is not None else cmds.currentTime(query=True)
            end = o["end"] if o["end"] is not None else start
            kwargs["frameRange"] = (start, end)

        cmds.select(nodes, replace=True)
        cmds.mayaUSDExport(**kwargs)
        return True
