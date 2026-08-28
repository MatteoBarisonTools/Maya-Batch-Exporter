"""Maya Batch Exporter - shelf button installer.

INSTALL: from a file browser (Finder / Explorer), drag this file into the Maya
viewport. Maya runs onMayaDroppedPythonFile(), which adds an "MBE" button to
your current shelf. Click it to open the tool.

The button is self-contained: it puts the package's parent folder on sys.path
(captured at install time), so it works even without the Maya.env PYTHONPATH.
You can also install manually from the Script Editor:

    import maya_batch_exporter.install.drag_and_drop_install as mbe_install
    mbe_install.install()
"""

import os

import maya.cmds as cmds
import maya.mel as mel

PACKAGE_NAME = "maya_batch_exporter"
BUTTON_LABEL = "MBE"
BUTTON_ANNOTATION = "Maya Batch Exporter - export scene / selection as separate files"
BUTTON_ICON = "menuIconFile.png"   # built-in Maya icon; overlay label identifies it


def _package_parent():
    """Return (parent_of_package, package_root) from this file's location.

    Layout: <parent>/maya_batch_exporter/install/drag_and_drop_install.py
    """
    here = os.path.dirname(os.path.abspath(__file__))     # .../maya_batch_exporter/install
    package_root = os.path.dirname(here)                  # .../maya_batch_exporter
    parent = os.path.dirname(package_root)                # .../PROJECTS
    return parent, package_root


def _launch_command():
    """Python the shelf button runs: ensure importable, then show the window."""
    parent, _ = _package_parent()
    return (
        "import sys\n"
        "_p = r'{parent}'\n"
        "if _p not in sys.path:\n"
        "    sys.path.insert(0, _p)\n"
        "import {pkg}.ui.main_window as _mbe\n"
        "_mbe.show()\n"
    ).format(parent=parent, pkg=PACKAGE_NAME)


def _current_shelf():
    top = mel.eval("$_mbe_tmp = $gShelfTopLevel")
    return cmds.tabLayout(top, query=True, selectTab=True)


def _remove_from_shelf(shelf):
    """Delete MBE buttons on one shelf. Returns how many were removed."""
    removed = 0
    for child in cmds.shelfLayout(shelf, query=True, childArray=True) or []:
        try:
            if cmds.shelfButton(child, query=True, label=True) == BUTTON_LABEL:
                cmds.deleteUI(child)
                removed += 1
        except Exception:
            pass  # Not a shelfButton (separator, etc.) - skip.
    return removed


def _all_shelves():
    top = mel.eval("$_mbe_tmp = $gShelfTopLevel")
    return cmds.tabLayout(top, query=True, childArray=True) or []


def install():
    """Add (or refresh) the MBE button on the current shelf."""
    shelf = _current_shelf()
    _remove_from_shelf(shelf)

    cmds.shelfButton(
        parent=shelf,
        label=BUTTON_LABEL,
        annotation=BUTTON_ANNOTATION,
        image=BUTTON_ICON,
        imageOverlayLabel=BUTTON_LABEL,
        overlayLabelColor=(0.9, 0.9, 0.9),
        command=_launch_command(),
        sourceType="python",
    )

    _save_shelves()
    cmds.inViewMessage(
        assistMessage="Maya Batch Exporter added to shelf '<hl>{}</hl>'".format(shelf),
        position="midCenter", fade=True)
    print("MBE: shelf button '{}' installed on shelf '{}'.".format(BUTTON_LABEL, shelf))


def uninstall():
    """Remove every MBE button from every shelf."""
    removed = sum(_remove_from_shelf(s) for s in _all_shelves())
    _save_shelves()
    print("MBE: removed {} shelf button(s).".format(removed))
    return removed


def _save_shelves():
    """Persist shelves so changes survive a Maya restart."""
    try:
        mel.eval('saveAllShelves $gShelfTopLevel')
    except Exception:
        pass


def onMayaDroppedPythonFile(*args):
    """Entry point Maya calls when this file is dropped into the viewport."""
    install()


if __name__ == "__main__":
    install()
