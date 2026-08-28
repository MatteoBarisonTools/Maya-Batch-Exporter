"""Run logging and per-asset sidecars.

A log_dir on an unreachable network share must never abort an export, so
resolve_log_dir() falls back to the OS temp dir.
"""

import datetime
import getpass
import json
import os
import tempfile


def resolve_log_dir(preferred):
    """First writable dir among (preferred, temp). Always returns something."""
    for candidate in (preferred, tempfile.gettempdir()):
        if not candidate:
            continue
        try:
            os.makedirs(candidate, exist_ok=True)
            probe = os.path.join(candidate, ".mbe_write_test")
            with open(probe, "w") as fh:
                fh.write("ok")
            os.remove(probe)
            return candidate
        except (IOError, OSError):
            continue
    return tempfile.gettempdir()


class RunLogger:
    """Collects lines, echoes them to Maya's output, writes the file on flush."""

    def __init__(self, log_dir="", enabled=True):
        self.enabled = enabled
        self.lines = []
        self.path = None
        if not enabled:
            return
        resolved = resolve_log_dir(log_dir)
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        self.path = os.path.join(resolved, "export_{}.log".format(stamp))
        if log_dir and resolved != log_dir:
            self.log("WARNING: log_dir '{}' not writable; using '{}'".format(
                log_dir, resolved))

    def log(self, msg):
        line = "[{}] {}".format(datetime.datetime.now().strftime("%H:%M:%S"), msg)
        self.lines.append(line)
        print("MBE " + line)

    def flush(self):
        if self.enabled and self.path:
            try:
                with open(self.path, "w") as fh:
                    fh.write("\n".join(self.lines) + "\n")
            except (IOError, OSError):
                pass


def write_sidecar(export_path, item, options):
    """Write <file>.mbe.json next to an export with provenance metadata."""
    meta = {
        "source_file": _current_scene(),
        "artist": getpass.getuser(),
        "date": datetime.datetime.now().isoformat(timespec="seconds"),
        "asset": item.get("name"),
        "nodes": item.get("nodes"),
        "maya_version": _maya_version(),
    }
    sidecar = os.path.splitext(export_path)[0] + ".mbe.json"
    try:
        with open(sidecar, "w") as fh:
            json.dump(meta, fh, indent=4)
    except (IOError, OSError):
        pass


def _current_scene():
    try:
        from maya import cmds
        return cmds.file(query=True, sceneName=True) or "<unsaved>"
    except Exception:
        return "<unknown>"


def _maya_version():
    try:
        from maya import cmds
        return cmds.about(query=True, version=True)
    except Exception:
        return "<unknown>"
