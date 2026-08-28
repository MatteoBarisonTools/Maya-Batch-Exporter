"""The interface every export format implements.

One tiny interface per format keeps the exporter loop free of per-format
branches, so adding a format later is just a new subclass.
"""


class FormatAdapter(object):
    ext = ""      # extension without the dot, e.g. "fbx"
    label = ""    # name shown in the UI

    def option_defaults(self):
        """Per-format options and their defaults (surfaced in the UI later)."""
        return {}

    def export(self, nodes, filepath, options):
        """Write `nodes` to `filepath`; return True on success.

        `nodes` are the cleaned, non-destructive duplicates from core.cleanup.
        `options` is the full ExportOptions dict - read the keys this format
        cares about (usually options[<ext>]).
        """
        raise NotImplementedError
