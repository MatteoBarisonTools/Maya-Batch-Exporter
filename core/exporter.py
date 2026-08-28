"""The export loop: collect -> name -> path -> overwrite -> export -> log.

The only public entry point of the engine. The UI just builds an options dict
and calls run(); the same call works headless from mayapy.

    run(options, progress=None)  execute; returns a summary dict
    plan(options)                preview (item -> output paths), writes nothing
"""

import copy
import os

from . import collector, naming
from . import cleanup as cleanup_mod
from . import logger as logger_mod
from .formats import get_adapter

DEFAULTS = {
    "scope": "selected",              # selected | scene | top_level_groups
    "granularity": "per_object",      # per_object | per_hierarchy | per_set | all_in_one
    "output_dir": "",
    "subfolder_per_asset": False,
    "formats": ["stub"],
    "naming": {
        "prefix": "", "suffix": "", "separator": "_",
        "find": "", "replace": "", "pad": 0, "case": None,   # case: None|upper|lower
    },
    "cleanup": {
        "move_to_origin": False, "freeze": False, "delete_history": False,
        "center_pivot": False, "triangulate": False,
    },
    "overwrite": "version_up",         # skip | overwrite | version_up
    "rename_root_to_stem": True,       # exported node name matches the file name
    "dry_run": False,
    "logging": {"enabled": True, "log_dir": "", "per_asset_sidecar": False},
}


def _merge(defaults, overrides):
    """Deep-merge overrides onto a copy of defaults (one level of nesting)."""
    merged = copy.deepcopy(defaults)
    for key, val in (overrides or {}).items():
        if isinstance(val, dict) and isinstance(merged.get(key), dict):
            merged[key].update(val)
        else:
            merged[key] = val
    return merged


def _stem_for(item, index, opts):
    n = opts["naming"]
    return naming.build_name(
        item["name"], prefix=n["prefix"], suffix=n["suffix"],
        separator=n["separator"], index=index, pad=n["pad"],
        find=n["find"], replace=n["replace"], case=n["case"])


def _target_dir(stem, opts):
    out = opts["output_dir"]
    return os.path.join(out, stem) if opts["subfolder_per_asset"] else out


def _resolve_overwrite(path, mode):
    """Return (action, final_path), where action is 'write' or 'skip'."""
    if not os.path.exists(path) or mode == "overwrite":
        return "write", path
    if mode == "skip":
        return "skip", path
    # version_up: use the next free _vNNN.
    root, ext = os.path.splitext(path)
    n = 1
    while os.path.exists("{}_v{:03d}{}".format(root, n, ext)):
        n += 1
    return "write", "{}_v{:03d}{}".format(root, n, ext)


def plan(options):
    """Preview what run() would produce, without writing anything.

    Returns [{"name", "nodes", "outputs": [path, ...]}]. Overwrite policy is
    applied so the paths match what a real run would write.
    """
    opts = _merge(DEFAULTS, options)
    rows = []
    for i, item in enumerate(collector.collect(opts["scope"], opts["granularity"]),
                             start=1):
        stem = _stem_for(item, i, opts)
        target_dir = _target_dir(stem, opts)
        outputs = []
        for fmt in opts["formats"]:
            try:
                ext = get_adapter(fmt).ext
            except ValueError:
                ext = fmt
            _action, path = _resolve_overwrite(
                os.path.join(target_dir, "{}.{}".format(stem, ext)), opts["overwrite"])
            outputs.append(path)
        rows.append({"name": item["name"], "nodes": item["nodes"], "outputs": outputs})
    return rows


def run(options, progress=None):
    """Run a batch export. Returns a summary dict; a failed asset never aborts
    the batch. `progress`, if given, is called as progress(done, total, path).
    """
    opts = _merge(DEFAULTS, options)
    summary = {"exported": [], "skipped": [], "failed": [], "planned": []}

    # Exporting duplicates and selects nodes, so remember the artist's
    # selection now and put it back in the finally below.
    cmds = None
    saved_selection = None
    try:
        from maya import cmds
        saved_selection = cmds.ls(selection=True, long=True)
    except Exception:
        cmds = None

    log = logger_mod.RunLogger(opts["logging"]["log_dir"], opts["logging"]["enabled"])
    log.log("=== Batch Export start (dry_run={}) ===".format(opts["dry_run"]))

    try:
        if not opts["output_dir"]:
            log.log("ERROR: no output_dir set. Aborting.")
            return summary

        items = collector.collect(opts["scope"], opts["granularity"])
        if not items:
            log.log("Nothing to export for scope={!r} granularity={!r}".format(
                opts["scope"], opts["granularity"]))
            return summary

        log.log("{} item(s), format(s)={}".format(len(items), opts["formats"]))
        total = len(items) * len(opts["formats"])
        done = 0

        for i, item in enumerate(items, start=1):
            stem = _stem_for(item, i, opts)
            target_dir = _target_dir(stem, opts)

            for fmt in opts["formats"]:
                path = None
                try:
                    adapter = get_adapter(fmt)
                    path = os.path.join(target_dir, "{}.{}".format(stem, adapter.ext))
                    action, path = _resolve_overwrite(path, opts["overwrite"])

                    if action == "skip":
                        log.log("SKIP (exists): {}".format(path))
                        summary["skipped"].append(path)
                    elif opts["dry_run"]:
                        log.log("PLAN {}  <-  {}".format(path, item["nodes"]))
                        summary["planned"].append(path)
                    else:
                        if not os.path.isdir(target_dir):
                            os.makedirs(target_dir)
                        rename_to = stem if opts["rename_root_to_stem"] else None
                        export_nodes, cleanup_fn = cleanup_mod.prepare(
                            item["nodes"], opts["cleanup"], rename_to=rename_to)
                        try:
                            adapter.export(export_nodes, path, opts)
                        finally:
                            cleanup_fn()
                        log.log("OK {}".format(path))
                        summary["exported"].append(path)
                        if opts["logging"]["per_asset_sidecar"]:
                            logger_mod.write_sidecar(path, item, opts)
                except Exception as err:
                    label = path or "<{}>".format(fmt)
                    log.log("FAIL {}: {}".format(label, err))
                    summary["failed"].append((label, str(err)))

                done += 1
                if progress:
                    try:
                        progress(done, total, path)
                    except Exception:
                        pass

        log.log("=== done: {} exported, {} planned, {} skipped, {} failed ===".format(
            len(summary["exported"]), len(summary["planned"]),
            len(summary["skipped"]), len(summary["failed"])))
        return summary
    finally:
        log.flush()
        if log.path:
            log.log("log written: {}".format(log.path))
        if cmds is not None and saved_selection is not None:
            try:
                if saved_selection:
                    cmds.select(saved_selection, replace=True)
                else:
                    cmds.select(clear=True)
            except Exception:
                pass
