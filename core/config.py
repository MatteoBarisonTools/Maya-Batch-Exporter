"""Settings, in three layers:

  1. Studio config  - config.json, owned by the pipeline team, read-only to
     artists. Relocatable via the MBE_CONFIG env var (e.g. a network path).
  2. User prefs      - mbe_prefs.json in the Maya user dir, written by the tool
     (last preset, last output dir...). Per-artist convenience.
  3. Presets         - named ExportOptions snapshots (added later).
"""

import json
import os

# config.json sits at the package root, one level up from this core/ module.
_PKG_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DEFAULT_STUDIO_CONFIG = os.path.join(_PKG_DIR, "config.json")

STUDIO_DEFAULTS = {
    "log_dir": "",
    "default_output_dir": "",
    "default_separator": "_",
    "default_formats": ["stub"],
    "allowed_formats": ["fbx", "obj", "abc", "usd", "stub"],
    "up_axis": "y",
    "unit_scale": 1.0,
}

USER_PREF_DEFAULTS = {
    "last_preset": "",
    "last_output_dir": "",
    "last_separator": "_",
    "window_geometry": "",
}


def studio_config_path():
    return os.environ.get("MBE_CONFIG") or _DEFAULT_STUDIO_CONFIG


def load_studio_config():
    data = dict(STUDIO_DEFAULTS)
    try:
        with open(studio_config_path(), "r") as fh:
            loaded = json.load(fh)
        data.update({k: v for k, v in loaded.items() if not k.startswith("_")})
    except (IOError, OSError, ValueError):
        pass  # No/broken studio config: use defaults.
    return data


def user_prefs_path():
    """Prefs file next to Maya's user prefs (falls back to home outside Maya)."""
    try:
        from maya import cmds
        base = cmds.internalVar(userAppDir=True)
    except Exception:
        base = os.path.expanduser("~")
    return os.path.join(base, "mbe_prefs.json")


def load_user_prefs():
    data = dict(USER_PREF_DEFAULTS)
    try:
        with open(user_prefs_path(), "r") as fh:
            data.update(json.load(fh))
    except (IOError, OSError, ValueError):
        pass
    return data


def save_user_prefs(prefs):
    """Merge and write prefs. Best-effort - never raises."""
    current = load_user_prefs()
    current.update(prefs or {})
    try:
        with open(user_prefs_path(), "w") as fh:
            json.dump(current, fh, indent=4)
        return True
    except (IOError, OSError):
        return False
