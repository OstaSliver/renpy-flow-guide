# -*- coding: utf-8 -*-
"""
extractor.py - Generic Ren'Py AST extractor for characters, choices, dialogues,
branching conditions, variable deltas, media assets, and scene flow edges.
"""
import glob
import os
import re

from .ast_unpickler import iter_ast_children, load_rpyc_ast

_CHAR_DEF_RE = re.compile(
    r"""(?:Dynamic)?Character\s*\(\s*(?:_\(\s*)?["']([^"'\n]{1,60})["']""",
    re.I,
)
_DEFINE_CHAR_LINE_RE = re.compile(
    r"""^\s*([a-zA-Z_]\w*)\s*=\s*(?:Dynamic)?Character\s*\(\s*(?:_\(\s*)?["']([^"'\n]{1,60})["']""",
    re.M,
)
_IMG_EXT_RE = re.compile(r"""["']([^"']+\.(?:jpg|jpeg|png|webp|avif))["']""", re.I)
_MOVIE_RE = re.compile(r"""play\s*=\s*["']([^"']+\.(?:webm|mp4|mkv|ogv))["']""", re.I)

_AUG_OP_RE = re.compile(r"""\b([a-zA-Z_]\w*(?:\.[a-zA-Z_]\w*)?)\s*([+-]=)\s*(-?\d+(?:\.\d+)?)""")
_ASSIGN_RE = re.compile(r"""^\s*([a-zA-Z_]\w*)\s*=\s*(.+)$""")
_FUNC_CALL_INT_RE = re.compile(r"""\b([a-zA-Z_]\w*)\s*\(\s*(-?\d+)\s*\)""")

_NOISE_VARS = {
    "tmp", "temp", "result", "loop", "i", "j", "k", "idx", "count",
    "config", "renpy", "style", "persistent",
}
_NOISE_PREFIXES = ("tmp", "_", "loop", "chat_new_", "bios_name_", "ui_")
_NOISE_CALLS = {"pause", "jump", "call", "hide", "show", "scene", "stop", "play", "with"}
_NOISE_VISUAL_TAGS = {"", "black", "white", "none"}

_CHAPTER_RE = re.compile(r"""(?:episode|ep|chapter|ch|day|act)[_\-\s]?(\d+)""", re.I)


def clean_renpy_text(s):
    if not s:
        return ""
    return re.sub(r"\{[^{}]*\}", "", str(s)).strip()


def _is_noise_var(name):
    low = name.lower()
    if low in _NOISE_VARS:
        return True
    return any(low.startswith(p) for p in _NOISE_PREFIXES)


def _is_ignored_visual_tag(tag):
    t = " ".join(str(tag or "").strip().split()).lower()
    return (not t) or (t in _NOISE_VISUAL_TAGS) or t.startswith("text ") or t == "text"


def _load_tl_strings(game_dir, lang):
    """Optionally load Menu/UI string translations from game/tl/<lang>/**/*.rpy."""
    tl_map = {}
    if not lang:
        return tl_map
    tl_dir = os.path.join(game_dir, "tl", lang)
    if not os.path.isdir(tl_dir):
        return tl_map
    old_pat = re.compile(r'^\s*old\s+"((?:[^"\\]|\\.)*)"\s*$', re.M)
    new_pat = re.compile(r'^\s*new\s+"((?:[^"\\]|\\.)*)"\s*$', re.M)
    for fp in glob.glob(os.path.join(tl_dir, "**", "*.rpy"), recursive=True):
        try:
            txt = open(fp, "r", encoding="utf-8", errors="replace").read()
        except Exception:
            continue
        lines = txt.splitlines()
        cur_old = None
        for ln in lines:
            mo = old_pat.match(ln)
            if mo:
                cur_old = mo.group(1).replace('\\"', '"').replace("\\n", "\n")
                continue
            mn = new_pat.match(ln)
            if mn and cur_old is not None:
                nv = mn.group(1).replace('\\"', '"').replace("\\n", "\n")
                if nv:
                    tl_map[cur_old] = nv
                cur_old = None
    return tl_map


class MediaResolver:
    """Resolves Ren'Py visual tags (files + Image/ATL/Movie definitions) and extracts renders."""

    def __init__(self, assets, out_assets_dir, img_defs, extract_images=True):
        self.assets = assets
        self.out_assets_dir = out_assets_dir
        self.img_defs = img_defs
        self.extract_images = extract_images
        self.cache = {}

    def is_movie_tag(self, tag):
        if not tag:
            return False
        norm = " ".join(tag.strip().split()).lower()
        if norm in self.img_defs and self.img_defs[norm]["movie"] and not self.img_defs[norm]["files"]:
            return True
        first = norm.split()[0]
        if first in self.img_defs and self.img_defs[first]["movie"] and not self.img_defs[first]["files"]:
            return True
        if norm.startswith("bg anim_") or first.startswith("anim_"):
            return True
        return False

    def _extract_record(self, rec, force_unique=False):
        _kind, _src, internal_name, _segs = rec
        base = os.path.splitext(os.path.basename(internal_name))[0].lower()
        ext = os.path.splitext(internal_name)[1].lower()
        if ext not in (".jpg", ".jpeg", ".png", ".webp", ".avif", ".gif"):
            return None
        if force_unique:
            parent = os.path.basename(os.path.dirname(internal_name)).lower()
            out_name = f"{base}__{parent}{ext}" if parent else f"{base}{ext}"
        else:
            out_name = f"{base}{ext}"
        out_name = re.sub(r"[^a-zA-Z0-9._-]", "_", out_name)

        if self.extract_images:
            os.makedirs(self.out_assets_dir, exist_ok=True)
            out_path = os.path.join(self.out_assets_dir, out_name)
            if not os.path.exists(out_path):
                blob = self.assets.read_bytes(rec)
                if not blob:
                    return None
                with open(out_path, "wb") as op:
                    op.write(blob)
        return f"assets/{out_name}"

    def _pick_by_basename(self, base_key, hint=""):
        recs = self.assets.by_basename.get(base_key)
        if not recs:
            return None
        if len(recs) == 1:
            return self._extract_record(recs[0], force_unique=False)
        hint_l = (hint or "").lower()
        chosen = recs[0]
        for rec in recs:
            parent = os.path.basename(os.path.dirname(rec[2])).lower()
            if parent and parent in hint_l:
                chosen = rec
                break
        return self._extract_record(chosen, force_unique=True)

    def resolve(self, tag, hint="", _seen=None):
        if not tag:
            return None
        norm = " ".join(tag.strip().split()).lower()
        if _is_ignored_visual_tag(norm) or self.is_movie_tag(norm):
            return None

        cache_key = f"{norm}|{hint}" if len(self.assets.by_basename.get(norm.split()[0], [])) > 1 else norm
        if cache_key in self.cache:
            return self.cache[cache_key]

        if _seen is None:
            _seen = set()
        if norm in _seen or len(_seen) > 6:
            return None
        _seen = _seen | {norm}

        candidates = [norm, norm.replace(" ", "_")]
        toks = norm.split()
        if toks[0] not in ("bg", "show", "scene", "text", "movie"):
            candidates.append(toks[0])
        elif len(toks) > 1:
            candidates.append(toks[1])

        rel_path = None
        for cand in candidates:
            if cand in self.img_defs:
                dinfo = self.img_defs[cand]
                for fpath in dinfo["files"]:
                    fl = fpath.lower()
                    if fl in self.assets.entries:
                        rel_path = self._extract_record(self.assets.entries[fl], force_unique=False)
                        if rel_path:
                            break
                    fbase = os.path.splitext(os.path.basename(fl))[0]
                    rel_path = self._pick_by_basename(fbase, hint)
                    if rel_path:
                        break
                if rel_path:
                    break
                for rtag in dinfo["refs"]:
                    rel_path = self.resolve(rtag, hint, _seen)
                    if rel_path:
                        break
                if rel_path:
                    break

        if not rel_path:
            for cand in candidates:
                if cand in self.assets.entries:
                    rel_path = self._extract_record(self.assets.entries[cand], force_unique=False)
                    if rel_path:
                        break
                rel_path = self._pick_by_basename(cand, hint)
                if rel_path:
                    break

        if rel_path:
            self.cache[cache_key] = rel_path
        return rel_path


def _index_file_labels(tree):
    label_map = {}

    def walk_idx(nodes):
        i = 0
        while i < len(nodes or []):
            n = nodes[i]
            t = type(n).__name__
            if t == "Label":
                nm = getattr(n, "name", "")
                blk = getattr(n, "block", None) or []
                if blk:
                    if nm:
                        label_map[nm] = blk
                    walk_idx(blk)
                else:
                    seq = []
                    j = i + 1
                    while j < len(nodes) and type(nodes[j]).__name__ != "Label":
                        seq.append(nodes[j])
                        j += 1
                    if nm and seq:
                        label_map[nm] = seq
                    walk_idx(seq)
            else:
                for cch in iter_ast_children(n):
                    walk_idx(cch)
            i += 1

    walk_idx(tree)
    return label_map


def _discover_globals(script_items):
    """First pass over all ASTs: discover Character(...) names & Image(...) definitions."""
    char_map = {}
    img_defs = {}
    parsed_scripts = []

    for rfn, raw in script_items:
        try:
            tree = load_rpyc_ast(raw)
        except Exception:
            continue
        if not tree:
            continue
        parsed_scripts.append((rfn, tree))

        def walk_init(nodes):
            for n in nodes or []:
                t = type(n).__name__
                if t == "Define":
                    varname = getattr(n, "varname", None)
                    src = getattr(getattr(n, "code", None), "source", "") or ""
                    if varname and src:
                        m = _CHAR_DEF_RE.search(src)
                        if m:
                            char_map[str(varname).lower()] = clean_renpy_text(m.group(1))
                elif t == "Python":
                    src = getattr(getattr(n, "code", None), "source", "") or ""
                    for m in _DEFINE_CHAR_LINE_RE.finditer(src):
                        char_map[m.group(1).lower()] = clean_renpy_text(m.group(2))
                elif t == "Image":
                    iname = " ".join(getattr(n, "imgname", ()) or ()).strip().lower()
                    if iname:
                        code_src = getattr(getattr(n, "code", None), "source", "") or ""
                        files = [m.group(1) for m in _IMG_EXT_RE.finditer(code_src)]
                        is_movie = ("Movie(" in code_src) or bool(_MOVIE_RE.search(code_src))
                        refs = []
                        atl = getattr(n, "atl", None)
                        if atl:
                            seen_obj = set()

                            def _walk_atl(obj, depth=0):
                                nonlocal is_movie
                                if depth > 7 or id(obj) in seen_obj:
                                    return
                                seen_obj.add(id(obj))
                                if isinstance(obj, str):
                                    s = obj.strip().strip("\"'")
                                    sl = s.lower()
                                    if any(sl.endswith(x) for x in (".jpg", ".jpeg", ".png", ".webp", ".avif")):
                                        files.append(s)
                                    elif sl.endswith((".webm", ".mp4", ".mkv")):
                                        is_movie = True
                                    elif s and not s.startswith("game/") and "(" not in s and len(s) < 90:
                                        refs.append(sl)
                                elif isinstance(obj, (list, tuple, set)):
                                    for x in obj:
                                        _walk_atl(x, depth + 1)
                                elif hasattr(obj, "__dict__"):
                                    for v in obj.__dict__.values():
                                        _walk_atl(v, depth + 1)
                                elif hasattr(obj, "expr"):
                                    _walk_atl(obj.expr, depth + 1)

                            _walk_atl(atl)
                        img_defs[iname] = {"files": files, "refs": refs, "movie": is_movie}

                for cch in iter_ast_children(n):
                    walk_init(cch)

        walk_init(tree)

    return parsed_scripts, char_map, img_defs


def _resolve_speaker(who, char_map):
    if not who:
        return "Narrator"
    wl = str(who).strip()
    if wl.lower() in char_map:
        return char_map[wl.lower()]
    if wl.lower() in ("mc", "player"):
        return "Protagonist"
    return wl.capitalize() if len(wl) <= 18 and wl.isidentifier() else wl


def _extract_python_effects(src):
    """Extract numeric deltas, function stat calls, and scalar variable assignments generically."""
    deltas = []      # (var, delta_num)
    calls = []       # (func, int_arg)
    assigns = []     # (var, value_str)

    for m in _AUG_OP_RE.finditer(src):
        vn, op, num_s = m.group(1), m.group(2), m.group(3)
        if _is_noise_var(vn):
            continue
        val = float(num_s) if "." in num_s else int(num_s)
        if op == "-=":
            val = -val
        deltas.append((vn, val))

    for m in _FUNC_CALL_INT_RE.finditer(src):
        fn, arg = m.group(1), int(m.group(2))
        if fn.lower() in _NOISE_CALLS or _is_noise_var(fn):
            continue
        calls.append((fn, arg))

    for ln in src.splitlines():
        ln = ln.strip()
        if not ln or ln.startswith(("if ", "elif ", "else:", "return", "for ", "while ", "global ")):
            continue
        m = _ASSIGN_RE.match(ln)
        if m:
            vn, rhs = m.group(1), m.group(2).strip()
            if _is_noise_var(vn):
                continue
            if len(rhs) <= 45 and "(" not in rhs:
                assigns.append((vn, rhs))

    return deltas, calls, assigns


def _infer_chapter(file_path, label="", scene=""):
    """Group scripts into clean generic Chapters/Sections for ANY Ren'Py project."""
    fl = (file_path or "").replace("\\", "/").lower()
    for src in (fl, (label or "").lower(), (scene or "").lower()):
        m = _CHAPTER_RE.search(src)
        if m:
            return f"Part {int(m.group(1))}"
    base = os.path.splitext(os.path.basename(fl))[0]
    parts = [p for p in fl.split("/") if p and p not in ("game", "scripts", "season1", "season2")]
    if len(parts) >= 2:
        return parts[0].replace("_", " ").title()
    return base.replace("_", " ").title() if base else "Main"


def _eval_save_condition(cond_str, save_vars):
    if not cond_str or cond_str == "True" or not save_vars:
        return True
    try:
        scope = {"_in_replay": False}
        scope.update(save_vars)
        return bool(eval(cond_str, {"__builtins__": {}}, scope))
    except Exception:
        return True


def _match_chosen_option(menu_items, save_vars):
    if not save_vars or len(menu_items) < 2:
        return -1
    var_counts = {}
    for it in menu_items:
        for vn, vv in it["flag_pairs"]:
            var_counts[(vn, vv)] = var_counts.get((vn, vv), 0) + 1

    scores = []
    for idx, it in enumerate(menu_items):
        if not _eval_save_condition(it["condition"], save_vars):
            scores.append((-999, idx))
            continue
        sc = 0
        for vn, expected in it["flag_pairs"]:
            if var_counts.get((vn, expected), 0) > 1 or vn not in save_vars:
                continue
            actual = save_vars[vn]
            if str(actual).lower() == expected.lower() or expected.strip("\"'") == str(actual):
                sc += 4
            elif expected in ("True", "False") and isinstance(actual, bool):
                sc -= 8
        scores.append((sc, idx))
    best_sc, best_idx = max(scores, key=lambda x: x[0])
    if best_sc > 0 and sum(1 for s, _ in scores if s == best_sc) == 1:
        return best_idx
    return -1


def extract_game_guide(
    game_dir,
    out_assets_dir,
    save_path=None,
    tl_lang=None,
    max_images_per_option=6,
    extract_images=True,
):
    """
    Scan a Ren'Py game's game/ directory and return normalized guide dataset:
      {
        "game_title": str,
        "has_save": bool,
        "chapters": [str, ...],
        "characters": [str, ...],
        "stats": {"menus": int, "options": int, "images": int, "edges": int},
        "menus": [...]
      }
    """
    from .ast_unpickler import load_renpy_save
    from .rpa_reader import GameAssetIndex

    assets = GameAssetIndex(game_dir)
    save_vars = load_renpy_save(save_path) if save_path else {}
    tl_map = _load_tl_strings(game_dir, tl_lang) if tl_lang else {}

    script_items = list(assets.iter_scripts())
    parsed_scripts, char_map, img_defs = _discover_globals(script_items)
    resolver = MediaResolver(assets, out_assets_dir, img_defs, extract_images=extract_images)

    raw_menus = []

    for rfn, tree in parsed_scripts:
        label_map = _index_file_labels(tree)

        def walk_tree(nodes, last_say=None, cur_scene="", cur_lbl="", parent_ast_key=None):
            ls = last_say
            cs = cur_scene
            lbl = cur_lbl
            for n in nodes or []:
                t = type(n).__name__
                if t == "Label":
                    lbl = getattr(n, "name", "") or lbl
                elif t == "Scene":
                    im = getattr(n, "imspec", None)
                    if im and len(im) > 0 and isinstance(im[0], (list, tuple)):
                        tag = " ".join(im[0])
                        if not _is_ignored_visual_tag(tag):
                            cs = tag
                elif t == "Say":
                    who = _resolve_speaker(getattr(n, "who", None), char_map)
                    what = clean_renpy_text(getattr(n, "what", ""))
                    ls = {"who": who, "en": what, "tl": tl_map.get(what, "")}
                elif t == "Menu":
                    items = getattr(n, "items", [])
                    menu_ast_key = f"{rfn}#{getattr(n, 'linenumber', 0)}#{id(n)}"

                    # Find shared convergence Jump targets across >=2 options
                    opt_jmp_counts = {}
                    for _, _, ob in items:
                        seen_j = set()

                        def _fj(bns):
                            for bn in bns or []:
                                if type(bn).__name__ == "Jump":
                                    jt = getattr(bn, "target", None)
                                    if jt:
                                        seen_j.add(jt)
                                for cch in iter_ast_children(bn):
                                    _fj(cch)

                        _fj(ob)
                        for jt in seen_j:
                            opt_jmp_counts[jt] = opt_jmp_counts.get(jt, 0) + 1
                    shared_jmps = {k for k, v in opt_jmp_counts.items() if v > 1}

                    menu_items = []
                    for cap, cond, block in items:
                        cap_clean = clean_renpy_text(cap)
                        cap_tl = tl_map.get(cap, tl_map.get(cap_clean, ""))

                        dialogues = []
                        scenes = []
                        branches = []
                        deltas = {}
                        calls = {}
                        flag_pairs = []
                        cond_effects = []
                        nested_menu_key = None
                        jump_target = None
                        jumps_seen = []

                        def _walk_opt(bns, branch_bucket=None, stop_on_menu=False, outer_conds=None):
                            nonlocal nested_menu_key, jump_target
                            if outer_conds is None:
                                outer_conds = []
                            for bn in bns or []:
                                bt = type(bn).__name__
                                if bt == "Menu":
                                    if nested_menu_key is None and not stop_on_menu:
                                        nested_menu_key = f"{rfn}#{getattr(bn, 'linenumber', 0)}#{id(bn)}"
                                    if stop_on_menu:
                                        return False
                                    continue
                                if bt == "Return" and stop_on_menu:
                                    return False
                                if bt == "Jump":
                                    tgt = getattr(bn, "target", None)
                                    if tgt:
                                        jumps_seen.append((tgt, branch_bucket))
                                        if jump_target is None and nested_menu_key is None:
                                            jump_target = tgt
                                elif bt == "Say":
                                    who = _resolve_speaker(getattr(bn, "who", None), char_map)
                                    what = clean_renpy_text(getattr(bn, "what", ""))
                                    entry = {"who": who, "en": what, "tl": tl_map.get(what, "")}
                                    if branch_bucket is not None:
                                        branch_bucket["dialogues"].append(entry)
                                    else:
                                        dialogues.append(entry)
                                elif bt in ("Scene", "Show"):
                                    im = getattr(bn, "imspec", None)
                                    if im and len(im) > 0 and isinstance(im[0], (list, tuple)):
                                        tg = " ".join(im[0])
                                        if not _is_ignored_visual_tag(tg):
                                            target_list = branch_bucket["scenes"] if branch_bucket is not None else scenes
                                            if tg not in target_list:
                                                target_list.append(tg)
                                elif bt == "Python":
                                    src = getattr(getattr(bn, "code", None), "source", "") or ""
                                    ds, cs_calls, assns = _extract_python_effects(src)
                                    if not outer_conds:
                                        for vn, dv in ds:
                                            deltas[vn] = deltas.get(vn, 0) + dv
                                        for fn, av in cs_calls:
                                            calls[fn] = calls.get(fn, 0) + av
                                        flag_pairs.extend(assns)
                                    else:
                                        parts_eff = []
                                        for vn, dv in ds:
                                            sign = "+" if dv > 0 else ""
                                            parts_eff.append(f"{vn} {sign}{dv}")
                                        for fn, av in cs_calls:
                                            sign = "+" if av > 0 else ""
                                            parts_eff.append(f"{fn}({sign}{av})")
                                        if parts_eff:
                                            cond_effects.append(f"If {' & '.join(outer_conds)} -> {', '.join(parts_eff)}")
                                elif bt == "If":
                                    entries = getattr(bn, "entries", [])
                                    if len(entries) >= 2 and branch_bucket is None and not stop_on_menu:
                                        sub_buckets = []
                                        for c_expr, sub_b in entries:
                                            sb = {"cond": str(c_expr), "dialogues": [], "scenes": []}
                                            _walk_opt(sub_b, branch_bucket=sb, stop_on_menu=False, outer_conds=outer_conds + [str(c_expr)])
                                            sub_buckets.append(sb)
                                        if any(sb["dialogues"] or sb["scenes"] for sb in sub_buckets):
                                            # Collapse trivial single-branch conditions unless >=2 branches differ
                                            non_empty = [sb for sb in sub_buckets if sb["dialogues"] or sb["scenes"]]
                                            if len(non_empty) >= 2:
                                                branches.extend(sub_buckets)
                                            else:
                                                for sb in non_empty:
                                                    dialogues.extend(sb["dialogues"])
                                                    for stg in sb["scenes"]:
                                                        if stg not in scenes:
                                                            scenes.append(stg)
                                    else:
                                        for c_expr, sub_b in entries:
                                            _walk_opt(sub_b, branch_bucket=branch_bucket, stop_on_menu=stop_on_menu, outer_conds=outer_conds + [str(c_expr)])
                                else:
                                    for cch in iter_ast_children(bn):
                                        ok = _walk_opt(cch, branch_bucket=branch_bucket, stop_on_menu=stop_on_menu, outer_conds=outer_conds)
                                        if ok is False and stop_on_menu:
                                            return False
                            return True

                        if block:
                            _walk_opt(block)
                            # Follow 1-hop option-specific Jump for missing outcome media
                            if not scenes and not branches and jumps_seen:
                                for jt, _bb in jumps_seen[:2]:
                                    if jt not in shared_jmps and jt in label_map:
                                        _walk_opt(label_map[jt][:25], stop_on_menu=True)
                                        if scenes:
                                            break

                        menu_items.append({
                            "caption": cap_clean,
                            "caption_tl": cap_tl,
                            "condition": None if (not cond or cond == "True") else str(cond),
                            "dialogues": dialogues,
                            "scenes": scenes,
                            "branches": branches,
                            "deltas": {k: v for k, v in deltas.items() if v != 0},
                            "calls": {k: v for k, v in calls.items() if v != 0},
                            "flag_pairs": flag_pairs,
                            "cond_effects": cond_effects,
                            "nested_menu_key": nested_menu_key,
                            "jump_target": jump_target,
                        })

                    if menu_items:
                        raw_menus.append({
                            "file": rfn,
                            "label": lbl,
                            "chapter": _infer_chapter(rfn, lbl, cs),
                            "scene": cs,
                            "context": ls,
                            "ast_key": menu_ast_key,
                            "parent_ast_key": parent_ast_key,
                            "items": menu_items,
                        })
                    for ch in iter_ast_children(n):
                        walk_tree(ch, ls, cs, lbl, menu_ast_key)
                    continue

                for ch in iter_ast_children(n):
                    walk_tree(ch, ls, cs, lbl, parent_ast_key)

        walk_tree(tree)

    # Sort menus cleanly by chapter + file
    def _chap_sort_key(m):
        ch = m["chapter"]
        mc = re.search(r"(\d+)", ch)
        return (0, int(mc.group(1)), m["file"]) if ch.startswith("Part ") and mc else (1, 0, ch + " " + m["file"])

    raw_menus.sort(key=_chap_sort_key)

    dataset = []
    all_chars = set()
    all_chapters = []

    def _collect_media(sc_list, hint, max_cnt):
        imgs, movies = [], []
        for s in sc_list or []:
            if resolver.is_movie_tag(s):
                mv = " ".join(s.strip().split())
                if mv not in movies:
                    movies.append(mv)
                continue
            p = resolver.resolve(s, hint=hint)
            if p and p not in imgs:
                imgs.append(p)
                if len(imgs) >= max_cnt:
                    break
        return imgs, movies

    for midx, m in enumerate(raw_menus, start=1):
        hint_ctx = f"{m['file']} {m['label']}"
        if m["chapter"] not in all_chapters:
            all_chapters.append(m["chapter"])

        rel_chars = set()
        if m["context"] and m["context"].get("who") not in (None, "Narrator"):
            rel_chars.add(m["context"]["who"])

        chosen_idx = _match_chosen_option(m["items"], save_vars) if save_vars else -1
        options_out = []

        for oidx, it in enumerate(m["items"]):
            for d in it["dialogues"]:
                if d["who"] not in ("Narrator", "Protagonist"):
                    rel_chars.add(d["who"])
            for br in it["branches"]:
                for d in br["dialogues"]:
                    if d["who"] not in ("Narrator", "Protagonist"):
                        rel_chars.add(d["who"])

            imgs, movies = _collect_media(it["scenes"], hint_ctx, max_images_per_option)
            branches_out = []
            for br in it["branches"]:
                b_imgs, b_mvs = _collect_media(br["scenes"], hint_ctx, max(2, max_images_per_option // 2))
                for mv in b_mvs:
                    if mv not in movies:
                        movies.append(mv)
                branches_out.append({
                    "cond": br["cond"],
                    "dialogues": br["dialogues"],
                    "images": b_imgs,
                })

            eff_pills = []
            for k, v in it["calls"].items():
                sign = "+" if v > 0 else ""
                eff_pills.append({"kind": "pos" if v > 0 else "neg", "text": f"{k}: {sign}{v}"})
            for k, v in it["deltas"].items():
                sign = "+" if v > 0 else ""
                eff_pills.append({"kind": "pos" if v > 0 else "neg", "text": f"{k} {sign}{v}"})
            for ce in it["cond_effects"]:
                eff_pills.append({"kind": "cond", "text": ce})

            dedup_flags = []
            seen_f = set()
            for fn, fv in it["flag_pairs"]:
                fs = f"{fn} = {fv}"
                if fs not in seen_f:
                    seen_f.add(fs)
                    dedup_flags.append(fs)

            is_chosen = (oidx == chosen_idx)
            is_locked = bool(save_vars and it["condition"] and not _eval_save_condition(it["condition"], save_vars))

            options_out.append({
                "index": oidx,
                "caption": it["caption"],
                "caption_tl": it["caption_tl"],
                "condition": it["condition"],
                "is_chosen": is_chosen,
                "is_locked": is_locked,
                "effects": eff_pills,
                "flags": dedup_flags[:8],
                "dialogues": it["dialogues"],
                "branches": branches_out,
                "images": imgs,
                "movies": movies,
                "jump_target": it["jump_target"],
                "_nested_menu_key": it["nested_menu_key"],
            })

        if not rel_chars:
            rel_chars.add("General")
        all_chars.update(rel_chars - {"General"})

        # Menu-level duplicate image promotion -> shared_images
        shared_images = []
        if len(options_out) >= 2:
            with_imgs = [o for o in options_out if o["images"]]
            if len(with_imgs) == len(options_out):
                common = set(with_imgs[0]["images"])
                for o in with_imgs[1:]:
                    common &= set(o["images"])
                if common:
                    shared_images = [im for im in with_imgs[0]["images"] if im in common]
                    for o in options_out:
                        o["images"] = [im for im in o["images"] if im not in common]
            elif len(with_imgs) >= 2:
                common = set(with_imgs[0]["images"])
                for o in with_imgs[1:]:
                    common &= set(o["images"])
                if common:
                    for o in with_imgs:
                        if len(o["images"]) > len(common):
                            o["images"] = [im for im in o["images"] if im not in common]

        if not shared_images and not any(o["images"] or any(b["images"] for b in o["branches"]) for o in options_out):
            if m.get("scene"):
                bg = resolver.resolve(m["scene"], hint=hint_ctx)
                if bg:
                    shared_images.append(bg)

        dataset.append({
            "id": midx,
            "chapter": m["chapter"],
            "file": m["file"],
            "label": m["label"],
            "context": m["context"],
            "chars": sorted(rel_chars),
            "chosen_idx": chosen_idx,
            "shared_images": shared_images,
            "options": options_out,
            "_ast_key": m["ast_key"],
            "_parent_ast_key": m["parent_ast_key"],
        })

    # Resolve Graph Transitions
    ast_to_idx = {}
    lbl_to_first_id = {}
    top_seq_by_file_chap = {}
    for d_idx, item in enumerate(dataset):
        ast_to_idx[item["_ast_key"]] = d_idx
        if item["label"] and item["label"] not in lbl_to_first_id:
            lbl_to_first_id[item["label"]] = item["id"]
        if not item["_parent_ast_key"]:
            top_seq_by_file_chap.setdefault((item["file"], item["chapter"]), []).append(d_idx)

    seq_next_id = {}
    for (_fp, _ch), idx_list in top_seq_by_file_chap.items():
        for pos in range(len(idx_list) - 1):
            seq_next_id[dataset[idx_list[pos]]["id"]] = dataset[idx_list[pos + 1]]["id"]

    edge_count = 0
    for item in dataset:
        cur_p = item.get("_parent_ast_key")
        root_id = item["id"]
        guard = 0
        while cur_p and cur_p in ast_to_idx and guard < 8:
            p_it = dataset[ast_to_idx[cur_p]]
            root_id = p_it["id"]
            cur_p = p_it.get("_parent_ast_key")
            guard += 1
        fallback_next = seq_next_id.get(root_id)

        for o in item["options"]:
            nk = o.pop("_nested_menu_key", None)
            jt = o.get("jump_target")
            nxt_id = None
            trans = "end"
            if nk and nk in ast_to_idx:
                nxt_id = dataset[ast_to_idx[nk]]["id"]
                trans = "sub"
            elif jt and jt in lbl_to_first_id and lbl_to_first_id[jt] != item["id"]:
                nxt_id = lbl_to_first_id[jt]
                trans = "jump"
            elif jt:
                trans = "end"
            elif fallback_next and fallback_next != item["id"]:
                nxt_id = fallback_next
                trans = "next"
            o["next_menu_id"] = nxt_id
            o["transition"] = trans
            if nxt_id:
                edge_count += 1

        item.pop("_ast_key", None)
        item.pop("_parent_ast_key", None)

    game_title = os.path.basename(os.path.dirname(assets.game_dir)) or os.path.basename(assets.game_dir)
    if game_title.lower() == "game":
        game_title = "Ren'Py Project"

    return {
        "game_title": game_title,
        "has_save": bool(save_vars),
        "chapters": all_chapters,
        "characters": sorted(all_chars),
        "stats": {
            "menus": len(dataset),
            "options": sum(len(m["options"]) for m in dataset),
            "images": len(resolver.cache),
            "edges": edge_count,
        },
        "menus": dataset,
    }
