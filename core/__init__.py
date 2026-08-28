"""Core engine - no Qt, no UI. Safe to import from mayapy / headless.

Modules with a hard Maya dependency (collector, cleanup) import maya.cmds
lazily inside their functions so this package imports cleanly outside Maya
too (e.g. for unit-testing naming/config with plain CPython).
"""
