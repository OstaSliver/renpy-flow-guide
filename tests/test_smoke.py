# -*- coding: utf-8 -*-
"""Synthetic end-to-end unit tests for renpy-flow-guide (no external game required)."""
import json
import os
import pickle
import re
import struct
import sys
import tempfile
import types
import unittest
import zlib

from renpy_flow_guide.extractor import extract_game_guide
from renpy_flow_guide.web_builder import build_html_app


class _Node:
    def __init__(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)


def _make_fake_ast_classes():
    renpy_mod = types.ModuleType("renpy")
    ast_mod = types.ModuleType("renpy.ast")
    renpy_mod.ast = ast_mod
    names = ("PyCode", "Define", "Label", "Scene", "Say", "Menu", "Python", "Jump", "If")
    classes = {}
    for nm in names:
        base = () if nm == "PyCode" else (_Node,)
        cls = type(nm, base, {"__module__": "renpy.ast"})
        setattr(ast_mod, nm, cls)
        classes[nm] = cls
    return renpy_mod, ast_mod, classes


def _pack_rpyc_rpc2_fixture(builder_fn):
    renpy_mod, ast_mod, cls = _make_fake_ast_classes()
    old_r = sys.modules.get("renpy")
    old_ra = sys.modules.get("renpy.ast")
    sys.modules["renpy"] = renpy_mod
    sys.modules["renpy.ast"] = ast_mod
    try:
        nodes = builder_fn(cls)
        payload = zlib.compress(pickle.dumps((None, nodes)))
    finally:
        if old_r is None:
            sys.modules.pop("renpy", None)
        else:
            sys.modules["renpy"] = old_r
        if old_ra is None:
            sys.modules.pop("renpy.ast", None)
        else:
            sys.modules["renpy.ast"] = old_ra
    slot_table = struct.pack("<III", 1, 10 + 24, len(payload)) + struct.pack("<III", 0, 0, 0)
    return b"RENPY RPC2" + slot_table + payload


def _build_rpa3(files_dict):
    # Minimal RPA-3.0 writer
    key = 0x12345678
    body = bytearray(b"RPA-3.0 " + b"0" * 16 + b" " + f"{key:08x}\n".encode("ascii"))
    idx = {}
    for name, raw in files_dict.items():
        off = len(body)
        body.extend(raw)
        idx[name.encode("utf-8")] = [(off ^ key, len(raw) ^ key, b"")]
    idx_off = len(body)
    body.extend(zlib.compress(pickle.dumps(idx)))
    header = f"RPA-3.0 {idx_off:016x} {key:08x}\n".encode("ascii")
    body[:len(header)] = header
    return bytes(body)


class SmokeTest(unittest.TestCase):
    def test_synthetic_rpa_and_ast_pipeline(self):
        # 1x1 valid PNG bytes
        tiny_png = (
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
            b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc```\x00\x00"
            b"\x00\x04\x00\x01\xf6\x178U\x00\x00\x00\x00IEND\xaeB`\x82"
        )

        def _build_nodes(c):
            def _pc(src):
                p = c["PyCode"]()
                p.source = src
                p.location = ("ep1_intro.rpy", 1)
                return p

            return [
                c["Define"](varname="al", code=_pc('Character("Alice", color="#fff")')),
                c["Label"](name="start", block=[
                    c["Scene"](imspec=(("bg_park",),)),
                    c["Say"](who="al", what="Should we go together?"),
                    c["Menu"](linenumber=20, items=[
                        ("Hold her hand", "True", [
                            c["Python"](code=_pc("affection += 2\nroute_alice = True")),
                            c["Scene"](imspec=(("scene_hand",),)),
                            c["Say"](who="al", what="That felt warm."),
                            c["Jump"](target="alice_after"),
                        ]),
                        ("Step back", "points > 0", [
                            c["Python"](code=_pc("affection -= 1\nroute_alice = False")),
                            c["Scene"](imspec=(("scene_away",),)),
                            c["Say"](who="al", what="Oh... okay."),
                        ]),
                    ]),
                    c["Label"](name="alice_after", block=[
                        c["Say"](who="al", what="Where next?"),
                        c["Menu"](linenumber=45, items=[
                            ("Cafe", "True", [c["Say"](who="al", what="Coffee sounds great!")]),
                            ("Home", "True", [c["Say"](who="al", what="See you tomorrow.")]),
                        ]),
                    ]),
                ]),
            ]

        with tempfile.TemporaryDirectory() as tmp:
            game_dir = os.path.join(tmp, "MyTestVN", "game")
            out_dir = os.path.join(tmp, "out")
            os.makedirs(game_dir, exist_ok=True)

            # Write .rpa containing script + images
            rpa_bytes = _build_rpa3({
                "ep1_intro.rpyc": _pack_rpyc_rpc2_fixture(_build_nodes),
                "images/bg_park.png": tiny_png,
                "images/scene_hand.png": tiny_png,
                "images/scene_away.png": tiny_png,
            })
            with open(os.path.join(game_dir, "archive.rpa"), "wb") as f:
                f.write(rpa_bytes)

            data = extract_game_guide(game_dir, os.path.join(out_dir, "assets"))
            self.assertEqual(data["stats"]["menus"], 2)
            self.assertEqual(data["stats"]["options"], 4)
            self.assertIn("Alice", data["characters"])
            self.assertGreaterEqual(data["stats"]["images"], 2)

            m1 = data["menus"][0]
            self.assertEqual(m1["context"]["who"], "Alice")
            opt0, opt1 = m1["options"][0], m1["options"][1]
            self.assertEqual(opt0["next_menu_id"], 2)
            self.assertEqual(opt0["transition"], "jump")
            self.assertIn("route_alice = True", opt0["flags"])
            self.assertEqual(opt1["condition"], "points > 0")
            self.assertEqual(opt0["images"], ["assets/scene_hand.png"])
            self.assertEqual(opt1["images"], ["assets/scene_away.png"])

            out_html = os.path.join(out_dir, "index.html")
            build_html_app(data, out_html)
            with open(out_html, "r", encoding="utf-8") as hf:
                html = hf.read()
            self.assertIn('<script id="guide-data" type="application/json">', html)
            payload_m = re.search(r'<script id="guide-data" type="application/json">(.*?)</script>', html, re.S)
            self.assertIsNotNone(payload_m)
            parsed = json.loads(payload_m.group(1).replace("<\\/", "</"))
            self.assertEqual(parsed["stats"]["menus"], 2)


if __name__ == "__main__":
    unittest.main()
