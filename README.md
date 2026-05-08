# emoji.sty — pdfLaTeX Emoji Package

A pdfLaTeX port of the `emoji` LaTeX package that renders emoji as inline images using the [Twemoji](https://github.com/twitter/twemoji) SVG set. The original package required LuaLaTeX and a colour OpenType font; this port works with plain **pdfLaTeX** by including each emoji as a PNG image via `\includegraphics`.

---

## Features

- `\emoji{name}` command works in pdfLaTeX documents
- 3 689 Twemoji images (128 px PNG, converted from the official SVG set)
- Emoji scale automatically with the surrounding font size
- Unicode CLDR names lowercased and hyphenated (e.g. `grinning-face`, `flag-united-states`)
- Compatible with `hyperref` — emoji in PDF bookmarks degrade gracefully to the codepoint string
- Configurable image directory and default size

---

## Requirements

| Tool | Purpose |
|------|---------|
| pdfLaTeX (TeX Live 2019+) | Compiling `.tex` documents |
| Python 3.8+ | Running the build/utility scripts |
| `rsvg-convert` (librsvg) | Converting SVG → PNG during the build |

Install `rsvg-convert` on macOS with Homebrew:

```bash
brew install librsvg
```

---

## Quick Start

### 1. Generate the image set

Run the build script once to download all Twemoji SVGs, convert them to PNG, and generate `emoji-table.def`:

```bash
python3 build_emoji.py
```

This creates:
- `emoji-images/<slug>.png` — one 128 px PNG per emoji
- `emoji-table.def` — LaTeX name-to-filename mapping table
- `example-all.tex` — showcase document listing every emoji

### 2. Use in a LaTeX document

```latex
\documentclass{article}
\usepackage{emoji}

\begin{document}
I love \emoji{pizza} and \emoji{rocket}.
\end{document}
```

Compile with pdfLaTeX:

```bash
pdflatex mydoc.tex
```

### 3. Build the example document

```bash
pdflatex example.tex
```

---

## Usage Reference

### `\emoji{name}`

Inserts an inline emoji scaled to the current font size.

```latex
Hello \emoji{grinning-face}, let's go \emoji{rocket}!
```

### `\setemojifontdir{path}`

Changes the directory where image files are looked up. Default is `./emoji-images/`.

```latex
\setemojifontdir{/usr/local/share/emoji-images}
```

### `\setlength{\emojidefaultsize}{<dim>}`

Sets the emoji height. Default is `0.85em` (scales with the font).

```latex
\setlength{\emojidefaultsize}{1.5em}          % global override
{\setlength{\emojidefaultsize}{2em}\emoji{fire}}  % local override
```

### `\setemojitable{path}`

Loads a custom emoji table instead of the default `emoji-table.def`. Must be called before `\begin{document}`.

```latex
\setemojitable{my-custom-table.def}
```

---

## Finding Emoji Names

Names follow the Unicode CLDR standard, lowercased with spaces replaced by hyphens.

| Emoji | Unicode Name | Command |
|-------|-------------|---------|
| 😀 | Grinning Face | `\emoji{grinning-face}` |
| ❤️ | Red Heart | `\emoji{red-heart}` |
| 🚀 | Rocket | `\emoji{rocket}` |
| 🔥 | Fire | `\emoji{fire}` |
| 🇺🇸 | Flag: United States | `\emoji{flag-united-states}` |
| 👩‍💻 | Woman Technologist | `\emoji{woman-technologist}` |
| 👍 | Thumbs Up | `\emoji{thumbs-up}` |
| 🍕 | Pizza | `\emoji{pizza}` |

Browse all available names in `emoji-table.def`, or see the full grid in `example-all.tex` / its compiled PDF.

---

## Project Structure

```
emoji/
├── emoji.sty              # LaTeX package (drop into your project or TEXMF tree)
├── emoji-table.def        # Auto-generated name → filename mapping (3 689 entries)
├── emoji-images/          # Auto-generated image directory
│   ├── grinning-face.png
│   ├── rocket.png
│   └── ...                # one PNG per emoji (~3 689 files)
├── build_emoji.py         # Full build: download SVGs, convert to PNG, write table
├── convert_to_png.py      # Re-convert existing SVGs to PNG (no download)
├── make_table.py          # Rebuild emoji-table.def from PNGs already on disk
├── rename_emoji.py        # Rename hex-named PNGs to slug names, rewrite table
├── example.tex            # Short demo document (10 emoji + usage guide)
├── example-all.tex        # Auto-generated: every emoji in a grid (all sections)
└── test-custom-table.tex  # Minimal test for a custom emoji table
```

---

## Scripts

### `build_emoji.py`

The main build script. Run this first, or whenever you want to refresh the image set.

1. Fetches the full Twemoji SVG file list from the GitHub API
2. Downloads every SVG from the jsDelivr CDN (parallel, 16 workers)
3. Converts each SVG to a 128 px PNG with `rsvg-convert`
4. Fetches Unicode CLDR names from `unicode-emoji-json`
5. Writes `emoji-table.def`
6. Renames PNG files from hex codepoints to slug names
7. Writes `example-all.tex`

```bash
python3 build_emoji.py
```

### `convert_to_png.py`

Re-converts all SVGs already in `emoji-images/` to PNG without re-downloading anything. Useful if you have the SVGs but need to regenerate the PNGs.

```bash
python3 convert_to_png.py
```

### `make_table.py`

Rebuilds `emoji-table.def` from the PNG files currently on disk. Use this if the table gets out of sync with the images.

```bash
python3 make_table.py
```

### `rename_emoji.py`

Renames PNG files from their raw hex codepoint names (e.g. `1F600.png`) to human-readable slug names (e.g. `grinning-face.png`) and updates `emoji-table.def` accordingly.

```bash
python3 rename_emoji.py
```

---

## Tips

### Documents with many emoji

pdfLaTeX keeps image files open while processing a page. If you use hundreds of emoji on a single page you may hit the OS open-file limit. Work around it by inserting `\clearpage` between dense sections, or raise the limit before compiling:

```bash
# macOS / Linux
ulimit -n 4096 && pdflatex mydoc.tex
```

### Compiling `example-all.tex`

The all-emoji document needs two passes for the table of contents:

```bash
pdflatex example-all.tex
pdflatex example-all.tex
```

### Using a system-wide installation

Copy `emoji.sty` and the `emoji-images/` directory to your local TEXMF tree, then run `texhash`. Point the package at the images with `\setemojifontdir`.

---

## License

`emoji.sty` is derived from the original `emoji` package by Xiangdong Zeng and is distributed under the [LaTeX Project Public License v1.3c](https://www.latex-project.org/lppl.txt) or later.

The Twemoji images are copyright Twitter, Inc. and other contributors, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Attribution: [Twemoji](https://github.com/twitter/twemoji).

The Python scripts in this repository are released under the MIT License.
