"""A no-op format for testing the pipeline without touching real exporters.

Writes a tiny text file describing what would have been exported, so the whole
flow (collect -> name -> subfolder -> overwrite -> write -> log) can run without
the FBX/OBJ/ABC/USD plugins.
"""

from .base import FormatAdapter


class StubFormat(FormatAdapter):
    ext = "stub"
    label = "Stub (test)"

    def export(self, nodes, filepath, options):
        with open(filepath, "w") as fh:
            fh.write("MBE STUB EXPORT\nnodes:\n")
            for node in nodes:
                fh.write("  - {}\n".format(node))
        return True
