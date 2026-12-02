# -*- coding: utf-8 -*-
"""
rpa_reader.py - Lightweight reader for Ren'Py .rpa archives (RPA-2.0 / 3.0 / 3.2)
and loose game/ assets without external dependencies.
"""
import glob
import os
import pickle
import zlib


class GameAssetIndex:
    """Unified lazy reader over loose files in game_dir and .rpa archives."""

    def __init__(self, game_dir):
        self.game_dir = os.path.abspath(game_dir)
        # internal_path_lower -> (source_type, path_or_rpa, internal_name, segments)
        self.entries = {}
        self.by_basename = {}
        self._scan()

    def _scan(self):
        # 1. Scan .rpa archives first (sorted so later patches override earlier ones)
        rpa_paths = sorted(glob.glob(os.path.join(self.game_dir, "*.rpa")))
        for rf in rpa_paths:
            self._index_rpa(rf)

        # 2. Scan loose files in game_dir (loose files override .rpa just like Ren'Py)
        for root, dirs, files in os.walk(self.game_dir):
            # Skip translation/cache/saves directories for asset scanning
            rel_root = os.path.relpath(root, self.game_dir).replace("\\", "/")
            if rel_root.startswith("cache") or rel_root.startswith("saves"):
                continue
            for fn in files:
                lower_fn = fn.lower()
                if lower_fn.endswith((".rpa", ".bak", ".txt", ".py", ".rpyb", ".rpyc_")):
                    continue
                fp = os.path.join(root, fn)
                rel = os.path.relpath(fp, self.game_dir).replace("\\", "/")
                key = rel.lower()
                rec = ("loose", fp, rel, None)
                self.entries[key] = rec

        # Build basename lookup index
        self.by_basename.clear()
        for rec in self.entries.values():
            internal_name = rec[2]
            base = os.path.splitext(os.path.basename(internal_name))[0].lower()
            self.by_basename.setdefault(base, []).append(rec)

    def _index_rpa(self, rpa_path):
        try:
            with open(rpa_path, "rb") as f:
                header = f.readline().decode("ascii", "replace").strip().split()
                if not header:
                    return
                magic = header[0]
                if magic.startswith("RPA-3.") and len(header) >= 3:
                    offset = int(header[1], 16)
                    key = int(header[2], 16)
                elif magic == "RPA-2.0" and len(header) >= 2:
                    offset = int(header[1], 16)
                    key = 0
                else:
                    return
                f.seek(offset)
                idx = pickle.loads(zlib.decompress(f.read()), encoding="bytes")
        except Exception:
            return

        for raw_name, segs in idx.items():
            name = raw_name.decode("utf-8", "replace") if isinstance(raw_name, bytes) else str(raw_name)
            norm_segs = []
            for seg in segs:
                off = seg[0] ^ key
                length = seg[1] ^ key
                start = seg[2] if len(seg) > 2 else b""
                if isinstance(start, str):
                    start = start.encode("latin1", "replace")
                norm_segs.append((off, length, start or b""))
            rec = ("rpa", rpa_path, name, norm_segs)
            self.entries[name.lower()] = rec

    def iter_scripts(self, exclude_prefixes=("tl/", "renpy/", "walkthrough/")):
        """Yield (internal_name, raw_bytes) for all .rpyc script files."""
        items = []
        for key, rec in self.entries.items():
            if not key.endswith(".rpyc"):
                continue
            if any(key.startswith(p) for p in exclude_prefixes):
                continue
            items.append(rec)
        items.sort(key=lambda r: r[2].lower())
        for rec in items:
            data = self.read_bytes(rec)
            if data is not None:
                yield rec[2], data

    def read_bytes(self, rec):
        kind, src_path, _name, segs = rec
        try:
            if kind == "loose":
                with open(src_path, "rb") as f:
                    return f.read()
            out = bytearray()
            with open(src_path, "rb") as f:
                for off, length, start in segs:
                    if start:
                        out.extend(start)
                    f.seek(off)
                    out.extend(f.read(length))
            return bytes(out)
        except Exception:
            return None
