"""Maya Batch Exporter window (PySide6).

A thin layer over the engine: each widget maps to a key in the ExportOptions
dict. The window gathers those values, feeds exporter.plan() for the live
preview and exporter.run() for the export. It holds no export logic itself.
"""

import os

from .qt import QtWidgets, maya_main_window
from ..core import exporter, config

# One live instance, so calling show() again doesn't stack windows.
_WINDOW = None


class MayaBatchExporterWindow(QtWidgets.QDialog):

    # (label shown, value stored) for each choice widget.
    SCOPES = [("Selected", "selected"),
              ("Whole scene", "scene"),
              ("Top-level groups", "top_level_groups")]
    GRANULARITIES = [("Per object", "per_object"),
                     ("Per hierarchy (group)", "per_hierarchy"),
                     ("Per selection set", "per_set"),
                     ("All in one file", "all_in_one")]
    SEPARATORS = [("Underscore  _", "_"), ("Hyphen  -", "-"),
                  ("Dot  .", "."), ("None", "")]
    CASES = [("Keep", None), ("UPPERCASE", "upper"), ("lowercase", "lower")]
    OVERWRITE = [("Version up (_v001)", "version_up"),
                 ("Skip existing", "skip"), ("Overwrite", "overwrite")]
    FORMATS = [("FBX", "fbx"), ("OBJ", "obj"), ("Alembic", "abc"), ("USD", "usd")]
    CLEANUP = [("Move to origin", "move_to_origin"),
               ("Freeze transforms", "freeze"),
               ("Delete history", "delete_history"),
               ("Center pivot", "center_pivot"),
               ("Triangulate", "triangulate")]

    def __init__(self, parent=None):
        super(MayaBatchExporterWindow, self).__init__(parent or maya_main_window())
        self.setWindowTitle("Maya Batch Exporter")
        self.setMinimumWidth(560)
        self._studio = config.load_studio_config()
        self._prefs = config.load_user_prefs()
        self._build()
        self._load_prefs()
        self.refresh_preview()

    # -- building the widgets --------------------------------------------

    def _build(self):
        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(8)

        root.addLayout(self._build_source())
        root.addWidget(self._build_output())
        root.addWidget(self._build_naming())
        root.addWidget(self._build_formats_and_cleanup())
        root.addWidget(self._build_preview(), stretch=1)
        root.addLayout(self._build_footer())

        # Re-preview whenever something that affects the output changes.
        for w in (self.cb_scope, self.cb_gran, self.cb_sep, self.cb_case,
                  self.cb_overwrite):
            w.currentIndexChanged.connect(self.refresh_preview)
        for w in (self.le_prefix, self.le_suffix, self.le_find, self.le_replace):
            w.textChanged.connect(self.refresh_preview)
        self.sp_pad.valueChanged.connect(self.refresh_preview)
        self.chk_subfolder.stateChanged.connect(self.refresh_preview)
        for chk in self._fmt_checks.values():
            chk.stateChanged.connect(self.refresh_preview)

    def _row(self, label, widget):
        box = QtWidgets.QHBoxLayout()
        lab = QtWidgets.QLabel(label)
        lab.setMinimumWidth(90)
        box.addWidget(lab)
        box.addWidget(widget, stretch=1)
        return box

    def _combo(self, pairs):
        cb = QtWidgets.QComboBox()
        for label, _val in pairs:
            cb.addItem(label)
        return cb

    def _build_source(self):
        box = QtWidgets.QHBoxLayout()
        self.cb_scope = self._combo(self.SCOPES)
        self.cb_gran = self._combo(self.GRANULARITIES)
        box.addLayout(self._row("Export:", self.cb_scope))
        box.addLayout(self._row("Split:", self.cb_gran))
        return box

    def _build_output(self):
        grp = QtWidgets.QGroupBox("Output")
        lay = QtWidgets.QVBoxLayout(grp)
        self.le_output = QtWidgets.QLineEdit()
        btn = QtWidgets.QPushButton("Browse...")
        btn.clicked.connect(self._pick_output)
        row = QtWidgets.QHBoxLayout()
        row.addWidget(QtWidgets.QLabel("Folder:"))
        row.addWidget(self.le_output, stretch=1)
        row.addWidget(btn)
        lay.addLayout(row)
        self.chk_subfolder = QtWidgets.QCheckBox("Create a subfolder per asset")
        lay.addWidget(self.chk_subfolder)
        return grp

    def _build_naming(self):
        grp = QtWidgets.QGroupBox("Naming")
        grid = QtWidgets.QGridLayout(grp)
        self.le_prefix = QtWidgets.QLineEdit()
        self.le_suffix = QtWidgets.QLineEdit()
        self.cb_sep = self._combo(self.SEPARATORS)
        self.le_find = QtWidgets.QLineEdit()
        self.le_replace = QtWidgets.QLineEdit()
        self.sp_pad = QtWidgets.QSpinBox()
        self.sp_pad.setRange(0, 8)
        self.cb_case = self._combo(self.CASES)

        grid.addWidget(QtWidgets.QLabel("Prefix"), 0, 0)
        grid.addWidget(self.le_prefix, 0, 1)
        grid.addWidget(QtWidgets.QLabel("Suffix"), 0, 2)
        grid.addWidget(self.le_suffix, 0, 3)
        grid.addWidget(QtWidgets.QLabel("Separator"), 1, 0)
        grid.addWidget(self.cb_sep, 1, 1)
        grid.addWidget(QtWidgets.QLabel("Counter pad"), 1, 2)
        grid.addWidget(self.sp_pad, 1, 3)
        grid.addWidget(QtWidgets.QLabel("Find"), 2, 0)
        grid.addWidget(self.le_find, 2, 1)
        grid.addWidget(QtWidgets.QLabel("Replace"), 2, 2)
        grid.addWidget(self.le_replace, 2, 3)
        grid.addWidget(QtWidgets.QLabel("Case"), 3, 0)
        grid.addWidget(self.cb_case, 3, 1)
        return grp

    def _build_formats_and_cleanup(self):
        grp = QtWidgets.QGroupBox("Formats & cleanup")
        lay = QtWidgets.QHBoxLayout(grp)

        fmt_box = QtWidgets.QVBoxLayout()
        fmt_box.addWidget(QtWidgets.QLabel("Formats"))
        self._fmt_checks = {}
        allowed = set(self._studio.get("allowed_formats", []))
        for label, key in self.FORMATS:
            chk = QtWidgets.QCheckBox(label)
            chk.setEnabled(key in allowed or not allowed)
            self._fmt_checks[key] = chk
            fmt_box.addWidget(chk)
        fmt_box.addStretch(1)

        clean_box = QtWidgets.QVBoxLayout()
        clean_box.addWidget(QtWidgets.QLabel("Cleanup (applied to a copy)"))
        self._clean_checks = {}
        for label, key in self.CLEANUP:
            chk = QtWidgets.QCheckBox(label)
            self._clean_checks[key] = chk
            clean_box.addWidget(chk)
        clean_box.addStretch(1)

        opt_box = QtWidgets.QVBoxLayout()
        opt_box.addWidget(QtWidgets.QLabel("On name clash"))
        self.cb_overwrite = self._combo(self.OVERWRITE)
        opt_box.addWidget(self.cb_overwrite)
        self.chk_rename = QtWidgets.QCheckBox("Rename node to file name")
        self.chk_rename.setChecked(True)
        opt_box.addWidget(self.chk_rename)
        self.chk_sidecar = QtWidgets.QCheckBox("Write .json sidecar")
        opt_box.addWidget(self.chk_sidecar)
        opt_box.addStretch(1)

        lay.addLayout(fmt_box)
        lay.addLayout(clean_box)
        lay.addLayout(opt_box)
        return grp

    def _build_preview(self):
        grp = QtWidgets.QGroupBox("Preview")
        lay = QtWidgets.QVBoxLayout(grp)
        self.tree = QtWidgets.QTreeWidget()
        self.tree.setHeaderLabels(["Asset", "Output file(s)"])
        self.tree.setColumnWidth(0, 180)
        self.tree.setRootIsDecorated(False)
        lay.addWidget(self.tree)
        self.lbl_count = QtWidgets.QLabel("")
        btn = QtWidgets.QPushButton("Refresh preview")
        btn.clicked.connect(self.refresh_preview)
        row = QtWidgets.QHBoxLayout()
        row.addWidget(self.lbl_count, stretch=1)
        row.addWidget(btn)
        lay.addLayout(row)
        return grp

    def _build_footer(self):
        box = QtWidgets.QVBoxLayout()
        self.progress = QtWidgets.QProgressBar()
        self.progress.setValue(0)
        box.addWidget(self.progress)
        row = QtWidgets.QHBoxLayout()
        self.chk_dry = QtWidgets.QCheckBox("Dry run (no files written)")
        row.addWidget(self.chk_dry)
        row.addStretch(1)
        self.btn_export = QtWidgets.QPushButton("Export")
        self.btn_export.setMinimumWidth(140)
        self.btn_export.clicked.connect(self._on_export)
        row.addWidget(self.btn_export)
        box.addLayout(row)
        return box

    # -- options <-> widgets ---------------------------------------------

    @staticmethod
    def _value(combo, pairs):
        return pairs[combo.currentIndex()][1]

    def options(self):
        return {
            "scope": self._value(self.cb_scope, self.SCOPES),
            "granularity": self._value(self.cb_gran, self.GRANULARITIES),
            "output_dir": self.le_output.text().strip(),
            "subfolder_per_asset": self.chk_subfolder.isChecked(),
            "formats": [k for k, chk in self._fmt_checks.items() if chk.isChecked()],
            "naming": {
                "prefix": self.le_prefix.text().strip(),
                "suffix": self.le_suffix.text().strip(),
                "separator": self._value(self.cb_sep, self.SEPARATORS),
                "find": self.le_find.text(),
                "replace": self.le_replace.text(),
                "pad": self.sp_pad.value(),
                "case": self._value(self.cb_case, self.CASES),
            },
            "cleanup": {k: chk.isChecked() for k, chk in self._clean_checks.items()},
            "overwrite": self._value(self.cb_overwrite, self.OVERWRITE),
            "rename_root_to_stem": self.chk_rename.isChecked(),
            "dry_run": self.chk_dry.isChecked(),
            "logging": {
                "enabled": True,
                "log_dir": self._studio.get("log_dir", ""),
                "per_asset_sidecar": self.chk_sidecar.isChecked(),
            },
        }

    def _load_prefs(self):
        self.le_output.setText(self._prefs.get("last_output_dir", ""))
        sep = self._prefs.get("last_separator", "_")
        for i, (_lab, val) in enumerate(self.SEPARATORS):
            if val == sep:
                self.cb_sep.setCurrentIndex(i)
        default_formats = self._studio.get("default_formats", ["fbx"])
        for key, chk in self._fmt_checks.items():
            chk.setChecked(key in default_formats)
        if not any(c.isChecked() for c in self._fmt_checks.values()):
            self._fmt_checks["fbx"].setChecked(True)

    def _save_prefs(self):
        config.save_user_prefs({
            "last_output_dir": self.le_output.text().strip(),
            "last_separator": self._value(self.cb_sep, self.SEPARATORS),
        })

    # -- actions ----------------------------------------------------------

    def _pick_output(self):
        start = self.le_output.text().strip() or os.path.expanduser("~")
        chosen = QtWidgets.QFileDialog.getExistingDirectory(
            self, "Choose output folder", start)
        if chosen:
            self.le_output.setText(chosen)
            self.refresh_preview()

    def refresh_preview(self):
        self.tree.clear()
        try:
            rows = exporter.plan(self.options())
        except Exception as err:
            self.lbl_count.setText("Preview error: {}".format(err))
            return
        files = 0
        for row in rows:
            names = [os.path.basename(p) for p in row["outputs"]]
            self.tree.addTopLevelItem(
                QtWidgets.QTreeWidgetItem([row["name"], "   ".join(names)]))
            files += len(names)
        self.lbl_count.setText("{} asset(s), {} file(s)".format(len(rows), files))

    def _on_export(self):
        opts = self.options()
        if not opts["output_dir"]:
            QtWidgets.QMessageBox.warning(self, "Maya Batch Exporter",
                                          "Choose an output folder first.")
            return
        if not opts["formats"]:
            QtWidgets.QMessageBox.warning(self, "Maya Batch Exporter",
                                          "Select at least one format.")
            return

        rows = exporter.plan(opts)
        self.progress.setMaximum(sum(len(r["outputs"]) for r in rows) or 1)
        self.progress.setValue(0)

        def on_progress(done, _total, _path):
            self.progress.setValue(done)
            QtWidgets.QApplication.processEvents()

        self.btn_export.setEnabled(False)
        try:
            summary = exporter.run(opts, progress=on_progress)
        finally:
            self.btn_export.setEnabled(True)
        self._save_prefs()

        msg = "Exported {}\nSkipped {}\nFailed {}".format(
            len(summary["exported"]), len(summary["skipped"]),
            len(summary["failed"]))
        if summary["failed"]:
            box = QtWidgets.QMessageBox(self)
            box.setWindowTitle("Export finished (with errors)")
            box.setText(msg)
            box.setDetailedText(
                "\n".join("{}: {}".format(p, e) for p, e in summary["failed"]))
            box.exec_()
        else:
            tail = "" if opts["dry_run"] else "\n\n" + opts["output_dir"]
            QtWidgets.QMessageBox.information(self, "Export finished", msg + tail)
        self.refresh_preview()


def show():
    """Create or re-show the single tool window."""
    global _WINDOW
    try:
        if _WINDOW:
            _WINDOW.close()
            _WINDOW.deleteLater()
    except Exception:
        pass
    _WINDOW = MayaBatchExporterWindow()
    _WINDOW.show()
    return _WINDOW
