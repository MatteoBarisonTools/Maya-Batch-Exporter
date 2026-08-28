"""Alembic (.abc) export via Maya's bundled AbcExport plugin.

Alembic bakes geometry, optionally per frame. Defaults to a single frame at the
current time (a static cache); set abc.start / abc.end for an animated range.

The Alembic job string is space-delimited, so output paths and node names must
not contain spaces - the naming engine already keeps names clean.
"""

from .base import FormatAdapter


def _cmds():
    from maya import cmds
    return cmds


class AlembicFormat(FormatAdapter):
    ext = "abc"
    label = "Alembic"

    def option_defaults(self):
        return {
            "start": None,            # None -> current frame
            "end": None,              # None -> same as start (single frame)
            "uv_write": True,
            "world_space": True,
            "write_visibility": True,
            "write_uv_sets": True,
            "data_format": "ogawa",   # "ogawa" (modern) or "hdf"
        }

    def export(self, nodes, filepath, options):
        cmds = _cmds()
        if not cmds.pluginInfo("AbcExport", query=True, loaded=True):
            cmds.loadPlugin("AbcExport", quiet=True)

        o = dict(self.option_defaults())
        o.update(options.get("abc", {}))
        start = o["start"] if o["start"] is not None else cmds.currentTime(query=True)
        end = o["end"] if o["end"] is not None else start

        parts = ["-frameRange {} {}".format(start, end)]
        if o["uv_write"]:
            parts.append("-uvWrite")
        if o["write_uv_sets"]:
            parts.append("-writeUVSets")
        if o["world_space"]:
            parts.append("-worldSpace")
        if o["write_visibility"]:
            parts.append("-writeVisibility")
        parts.append("-dataFormat {}".format(o["data_format"]))
        parts += ["-root {}".format(node) for node in nodes]
        parts.append("-file {}".format(filepath.replace("\\", "/")))

        # Python command form avoids MEL quote-escaping around the job string.
        cmds.AbcExport(jobArg=" ".join(parts))
        return True
