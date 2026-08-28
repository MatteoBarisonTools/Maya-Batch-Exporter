"""Format registry. Add a format by importing its adapter and listing it here."""

from .stub import StubFormat
from .fbx import FbxFormat
from .obj import ObjFormat
from .alembic import AlembicFormat
from .usd import UsdFormat

_REGISTRY = {
    "stub": StubFormat,
    "fbx": FbxFormat,
    "obj": ObjFormat,
    "abc": AlembicFormat,
    "usd": UsdFormat,
}


def register(key, adapter_cls):
    _REGISTRY[key] = adapter_cls


def get_adapter(fmt):
    cls = _REGISTRY.get(fmt)
    if cls is None:
        raise ValueError("Unknown / unregistered format: {!r}".format(fmt))
    return cls()


def available_formats():
    return sorted(_REGISTRY.keys())
