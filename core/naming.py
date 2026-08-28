"""Building and sanitizing output file names. Pure Python, no Maya."""

import re

# Characters Windows forbids in a filename, plus control chars. We sanitize to
# Windows' rules (the strictest of the three OSes) so names stay portable.
_ILLEGAL = re.compile(r'[<>:"/\\|?*\x00-\x1f]')

# Windows also refuses these as bare file stems, even with an extension.
_WINDOWS_RESERVED = {
    "con", "prn", "aux", "nul",
    *("com{}".format(i) for i in range(1, 10)),
    *("lpt{}".format(i) for i in range(1, 10)),
}

# Separator dropdown in the UI: label -> character. Kept to safe choices only.
SAFE_SEPARATORS = {
    "underscore": "_",
    "hyphen": "-",
    "dot": ".",
    "none": "",
}


def sanitize(name):
    """Strip illegal characters and fix edges Windows won't accept."""
    name = _ILLEGAL.sub("", name)
    name = name.strip().rstrip(". ")  # no trailing dots or spaces on Windows
    if not name:
        return "unnamed"
    if name.lower() in _WINDOWS_RESERVED:
        name = "_" + name
    return name


def build_name(base, prefix="", suffix="", separator="_",
               index=None, pad=0, find="", replace="", case=None):
    """Assemble a sanitized file stem (no extension) from the parts.

    Empty prefix/suffix collapse cleanly, so you never get a leading or
    trailing separator.
    """
    if find:
        base = base.replace(find, replace)

    parts = [p for p in (prefix, base, suffix) if p]
    stem = separator.join(parts) if separator else "".join(parts)

    if pad and index is not None:
        counter = str(index).zfill(pad)
        stem = separator.join([stem, counter]) if separator else stem + counter

    if case == "upper":
        stem = stem.upper()
    elif case == "lower":
        stem = stem.lower()

    return sanitize(stem)
