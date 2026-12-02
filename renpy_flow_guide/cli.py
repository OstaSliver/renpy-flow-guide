# -*- coding: utf-8 -*-
"""CLI entry point for renpy-flow-guide."""
import argparse
import json
import os
import sys
import time

from .extractor import extract_game_guide
from .web_builder import build_html_app


def _resolve_game_dir(path_str):
    p = os.path.abspath(path_str)
    sub_game = os.path.join(p, "game")
    if os.path.isdir(sub_game):
        return sub_game
    if os.path.isdir(p):
        return p
    raise FileNotFoundError(f"Game directory not found: {p}")


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="renpy-flow-guide",
        description="Generate an offline Interactive Choice Guide & Scene Flow Graph HTML from any Ren'Py game.",
    )
    parser.add_argument(
        "game_path",
        help="Path to the Ren'Py game root folder (or its 'game/' subfolder).",
    )
    parser.add_argument(
        "-o", "--out",
        default="output",
        help="Output folder for index.html and assets/ (default: ./output).",
    )
    parser.add_argument(
        "--save",
        default=None,
        help="Optional Ren'Py .save file to highlight chosen/locked options.",
    )
    parser.add_argument(
        "--tl",
        default=None,
        help="Optional translation language folder name under game/tl/ (e.g. 'thai', 'spanish').",
    )
    parser.add_argument(
        "--title",
        default=None,
        help="Custom title shown in the generated web app.",
    )
    parser.add_argument(
        "--max-images",
        type=int,
        default=6,
        help="Maximum renders to extract per choice option (default: 6).",
    )
    parser.add_argument(
        "--no-images",
        action="store_true",
        help="Skip extracting images from .rpa/images (generate text & flow graph only).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Also write extracted dataset JSON to <out>/guide_data.json.",
    )

    args = parser.parse_args(argv)
    t0 = time.time()

    game_dir = _resolve_game_dir(args.game_path)
    out_dir = os.path.abspath(args.out)
    out_assets = os.path.join(out_dir, "assets")
    out_html = os.path.join(out_dir, "index.html")

    print(f"Scanning Ren'Py game: {game_dir}")
    data = extract_game_guide(
        game_dir=game_dir,
        out_assets_dir=out_assets,
        save_path=args.save,
        tl_lang=args.tl,
        max_images_per_option=max(1, args.max_images),
        extract_images=not args.no_images,
    )
    build_html_app(data, out_html, title=args.title)

    if args.json:
        json_path = os.path.join(out_dir, "guide_data.json")
        with open(json_path, "w", encoding="utf-8") as jf:
            json.dump(data, jf, ensure_ascii=False, indent=2)
        print(f"JSON exported: {json_path}")

    st = data["stats"]
    print(
        f"Done in {time.time() - t0:.2f}s | "
        f"Menus: {st['menus']} | Options: {st['options']} | "
        f"Edges: {st['edges']} | Images: {st['images']}"
    )
    print(f"Open in browser: {out_html}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
