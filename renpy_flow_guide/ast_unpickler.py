# -*- coding: utf-8 -*-
"""
ast_unpickler.py - Safe, dependency-free Ren'Py 7/8 .rpyc AST and .save loader.
"""
import io
import pickle
import struct
import zipfile
import zlib


class AstDummy:
    """Fallback placeholder for unpickled Ren'Py AST / store objects."""

    def __setstate__(self, state):
        if isinstance(state, dict):
            self.__dict__.update(state)
        elif isinstance(state, tuple):
            for part in state:
                if isinstance(part, dict):
                    self.__dict__.update(part)


class PyCode:
    def __setstate__(self, state):
        if isinstance(state, dict):
            self.source = state.get("source", "")
            self.location = state.get("location", "")
        elif isinstance(state, tuple):
            self.source = state[1] if len(state) > 1 else ""
            self.location = state[2] if len(state) > 2 else ""


class PyExpr(str):
    def __new__(cls, s="", filename="", linenumber=0, *args):
        return str.__new__(cls, s)


class RevertableList(list):
    def __setstate__(self, state):
        if isinstance(state, list):
            self.extend(state)


class RevertableDict(dict):
    def __setstate__(self, state):
        if isinstance(state, dict):
            self.update(state)


class RevertableSet(set):
    def __setstate__(self, state):
        if isinstance(state, (list, set, tuple)):
            self.update(state)


_TYPE_CACHE = {}


def _make_stub_type(module, name):
    key = (module, name)
    if key not in _TYPE_CACHE:
        _TYPE_CACHE[key] = type(name, (AstDummy,), {"__module__": module})
    return _TYPE_CACHE[key]


class SafeRenpyUnpickler(pickle.Unpickler):
    def find_class(self, module, name):
        if name == "PyCode":
            return PyCode
        if name == "PyExpr":
            return PyExpr
        if name in ("RevertableList", "_RevertableList"):
            return RevertableList
        if name in ("RevertableDict", "_RevertableDict"):
            return RevertableDict
        if name in ("RevertableSet", "_RevertableSet"):
            return RevertableSet
        if module.startswith(("renpy", "store")):
            return _make_stub_type(module, name)
        try:
            return super().find_class(module, name)
        except Exception:
            return _make_stub_type(module, name)


def load_rpyc_ast(raw_bytes):
    """Parse raw .rpyc bytes (RPC2 or legacy zlib) into a list of AST nodes."""
    if not raw_bytes:
        return None
    if raw_bytes[:10] == b"RENPY RPC2":
        pos = 10
        slots = {}
        while pos + 12 <= len(raw_bytes):
            sl, st, ln = struct.unpack("<III", raw_bytes[pos:pos + 12])
            pos += 12
            if sl == 0:
                break
            slots[sl] = raw_bytes[st:st + ln]
        if 1 not in slots:
            return None
        payload = zlib.decompress(slots[1])
    else:
        payload = zlib.decompress(raw_bytes)

    obj = SafeRenpyUnpickler(io.BytesIO(payload), encoding="utf-8", errors="replace").load()
    if isinstance(obj, tuple) and len(obj) == 2:
        return obj[1]
    return obj


def iter_ast_children(node):
    """Yield child node lists contained inside a Ren'Py AST node."""
    blk = getattr(node, "block", None)
    if isinstance(blk, list):
        yield blk
    entries = getattr(node, "entries", None)
    if isinstance(entries, list):
        for ent in entries:
            if isinstance(ent, tuple) and len(ent) >= 2 and isinstance(ent[1], list):
                yield ent[1]
    items = getattr(node, "items", None)
    if isinstance(items, list):
        for it in items:
            if isinstance(it, tuple) and len(it) >= 3 and isinstance(it[2], list):
                yield it[2]


def load_renpy_save(save_path):
    """Load simple scalar variables from a Ren'Py .save zip archive (if provided)."""
    store_vars = {}
    if not save_path:
        return store_vars
    with zipfile.ZipFile(save_path, "r") as zf:
        if "log" not in zf.namelist():
            return store_vars
        log_bytes = zf.read("log")
    obj = SafeRenpyUnpickler(io.BytesIO(log_bytes), encoding="utf-8", errors="replace").load()
    roots = getattr(obj, "roots", None)
    if not isinstance(roots, dict):
        return store_vars
    for k, v in roots.items():
        ks = str(k)
        if ks.startswith("store.") and isinstance(v, (bool, int, float, str)):
            store_vars[ks[6:]] = v
    return store_vars
