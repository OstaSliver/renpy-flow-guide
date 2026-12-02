# renpy-flow-guide

A zero-dependency Python tool that scans any **Ren'Py** game (`game/` folder with `.rpa` archives or loose `.rpyc` scripts) and generates a standalone, offline **Interactive Choice Walkthrough & Scene Flow Graph** web app (`index.html`).

Inspired by node-based *Ren'Py Save Graph* visualizers — showing **every choice branch, sample dialogue lines, conditions, variable/stat deltas, extracted game renders, and scene-to-scene transitions** in a pan-and-zoom flowchart with a variable Inspector.

---

## Features

- **Universal Ren'Py 7 / 8 Support (Zero Dependencies):** Pure Python 3.8+ standard library (`pickle`, `zlib`, `struct`). No Ren'Py SDK or third-party packages required.
- **RPA Archive & Loose Script Reader:** Supports `RPA-3.0`, `RPA-3.2`, `RPA-2.0`, and unpacked `.rpyc` / `images/` folders directly.
- **Automatic Discovery:**
  - Discovers `Character("Name", ...)` speaker definitions directly from script ASTs.
  - Resolves `Scene` / `Show` visual tags, `image ... = ...` ATL/composite animations, and flags `Movie(...)` `.webm`/`.mp4` clips.
  - Automatically deduplicates shared quiz/background renders so every option isn't cluttered with identical images.
- **Two Synced Views in One Offline HTML App:**
  1. **Story Choices & Renders:** Searchable, chapter/character-filtered expandable cards showing conditions, stat deltas (`+=`, `-=`, helper calls), flags, dialogues, and 1080p lightbox renders.
  2. **Scene Flow Graph + Inspector:** Pan-and-zoom node graph (`Local Flow` around a menu or `Full Chapter` DAG) with curved SVG arrows, sample quotes & stat pills on cards, keyword/variable highlighting, and a right-side Inspector table.
- **Optional `.save` & Translation Support:**
  - `--save <slot.save>` highlights options chosen in your save and marks locked choices.
  - `--tl <lang>` loads string translations from `game/tl/<lang>/`.

---

## Quick Start

1. Clone this repository:
   ```bash
   git clone https://github.com/OstaSliver/renpy-flow-guide.git
   cd renpy-flow-guide
   ```

2. Run against any Ren'Py game folder (either the game root or its `game/` directory):
   ```bash
   python generate.py "C:\Path\To\YourGame" -o output
   ```

3. Open `output/index.html` in any modern browser.

### Useful CLI Options

```text
python generate.py <game_path> [options]

Options:
  -o, --out DIR          Output directory for index.html and assets/ (default: ./output)
  --save FILE.save       Highlight choices/conditions against a Ren'Py .save file
  --tl LANG              Load UI/choice translations from game/tl/<LANG>/
  --title "Game Name"    Override page title
  --max-images N         Max renders extracted per choice option (default: 6)
  --no-images            Generate choices & flow graph without extracting images
  --json                 Also export raw extracted dataset as guide_data.json
```

---

## Running Tests

```bash
python -m unittest discover -s tests -v
```

---

## Disclaimer

This tool reads local game files already on your machine for personal walkthrough viewing, route inspection, and modding research. Do not redistribute copyrighted game assets extracted by the tool.
