# Maya Batch Exporter

A Maya tool for exporting a scene - or a selection - as **separate files** into a
folder, rather than the single combined file that native *Export Selection*
produces. Built for Maya 2025+ (Python 3, PySide6) and portable across Windows,
macOS and Linux.

## Features

- **Scope**: export the whole scene, the current selection, or top-level groups.
- **Split**: one file per object, per hierarchy (group), per selection set, or
  everything in one file.
- **Formats**: FBX, OBJ, Alembic (`.abc`), USD.
- **Naming**: prefix / suffix, choice of separator, find & replace, zero-padded
  counter, case - with a live preview of the resulting filenames.
- **Subfolder per asset**, so each export lands in its own folder.
- **Non-destructive cleanup**: move to origin, freeze transforms, delete history,
  center pivot, triangulate - all applied to a *copy*; the live scene is never
  touched.
- **Overwrite policy**: version up (`_v001`), skip, or overwrite.
- **Logging** to a configurable folder (a network share is fine), optional
  per-asset `.json` sidecars, and the artist's selection restored after export.

## Install

Clone into a folder named `maya_batch_exporter` somewhere on Maya's Python path:

```
git clone git@github.com:MatteoBarisonTools/Maya-Batch-Exporter.git maya_batch_exporter
```

Point Maya at the folder that *contains* the package. Either add a line to your
`Maya.env`:

```
PYTHONPATH = /path/to/parent/of/maya_batch_exporter
```

or drag `install/drag_and_drop_install.py` into the Maya viewport to add an
**MBE** shelf button (it wires the path itself).

## Usage

Click the **MBE** shelf button, or run:

```python
import maya_batch_exporter.ui.main_window as mw
mw.show()
```

Choose scope / split / formats / naming, pick an output folder, and export. The
preview updates as you go; **Dry run** reports the plan without writing files.

## Layout

```
maya_batch_exporter/
  core/       export engine (no UI; usable headless from mayapy)
    formats/  one adapter per format
  ui/         PySide6 window
  install/    drag-and-drop shelf-button installer
  config.json studio/pipeline settings
```

## Configuration

`config.json` holds pipeline-owned defaults (allowed formats, log dir, up-axis,
units); it can be relocated to a shared path via the `MBE_CONFIG` environment
variable. Per-artist preferences (last output folder, last separator) are saved
next to Maya's user prefs.
