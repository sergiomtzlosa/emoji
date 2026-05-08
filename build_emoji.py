#!/usr/bin/env python3
"""
build_emoji.py
--------------
1. Fetch the full list of Twemoji SVG files from the GitHub API.
2. Download every SVG into emoji-images/<UPPER>.svg
3. Convert each SVG to PDF with rsvg-convert.
4. Fetch Unicode CLDR emoji names from unicode-emoji-json (GitHub raw).
5. Write emoji-table.def  (pdfLaTeX-compatible hex-codepoint table).
6. Write example-all.tex  (shows every emoji in a grid).
"""

import json
import os
import re
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

IMGDIR = "emoji-images"
os.makedirs(IMGDIR, exist_ok=True)

# ── 1. Get the list of SVG files from the GitHub tree ──────────────────────
print("Fetching Twemoji file list from GitHub …")
url = "https://api.github.com/repos/twitter/twemoji/git/trees/master?recursive=1"
req = urllib.request.Request(url, headers={"User-Agent": "build_emoji.py"})
with urllib.request.urlopen(req) as r:
    tree = json.loads(r.read())

svg_paths = [
    x["path"] for x in tree["tree"]
    if x["path"].startswith("assets/svg/") and x["path"].endswith(".svg")
]
print(f"  Found {len(svg_paths)} SVG files.")

# ── 2. Download SVGs (parallel, skip already-present files) ────────────────
CDN = "https://cdn.jsdelivr.net/gh/twitter/twemoji@14.0.2/assets/svg/"

def download_svg(path):
    fname = os.path.basename(path)          # e.g. 1f600.svg
    upper = fname[:-4].upper()              # e.g. 1F600
    dest_svg = os.path.join(IMGDIR, upper + ".svg")
    # PNG will be renamed to slug later; use hex name as intermediate
    dest_png = os.path.join(IMGDIR, upper + ".png")
    if os.path.exists(dest_png):
        return upper, "cached"
    if not os.path.exists(dest_svg):
        svg_url = CDN + fname
        try:
            urllib.request.urlretrieve(svg_url, dest_svg)
        except Exception as e:
            return upper, f"download-error: {e}"
    # Convert SVG → PNG (avoids PDF version conflicts and open-file limits)
    try:
        subprocess.run(
            ["rsvg-convert", "-w", "128", "-h", "128", "-o", dest_png, dest_svg],
            check=True, capture_output=True
        )
    except subprocess.CalledProcessError as e:
        return upper, f"convert-error: {e.stderr.decode()[:80]}"
    return upper, "ok"

print("Downloading and converting SVGs (parallel, 16 workers) …")
results = {}
with ThreadPoolExecutor(max_workers=16) as ex:
    futures = {ex.submit(download_svg, p): p for p in svg_paths}
    done = 0
    for f in as_completed(futures):
        upper, status = f.result()
        results[upper] = status
        done += 1
        if done % 200 == 0 or done == len(svg_paths):
            print(f"  {done}/{len(svg_paths)} …")

ok     = [k for k, v in results.items() if v in ("ok", "cached")]
errors = [k for k, v in results.items() if v not in ("ok", "cached")]
print(f"  OK: {len(ok)}   Errors: {len(errors)}")
if errors:
    print("  Errors:", errors[:10])

# ── 3. Fetch Unicode CLDR emoji names ──────────────────────────────────────
print("Fetching Unicode CLDR emoji name data …")
cldr_url = ("https://raw.githubusercontent.com/muan/unicode-emoji-json/"
            "main/data-by-emoji.json")
req2 = urllib.request.Request(cldr_url, headers={"User-Agent": "build_emoji.py"})
try:
    with urllib.request.urlopen(req2) as r:
        cldr = json.loads(r.read())
    print(f"  Loaded {len(cldr)} CLDR entries.")
except Exception as e:
    print(f"  Warning: could not load CLDR data ({e}). Names will be codepoints.")
    cldr = {}

def char_to_hex(ch):
    """Single Unicode character → upper-hex codepoint string."""
    return format(ord(ch), "X")

def emoji_to_hex(emoji_str):
    """
    Convert an emoji string (possibly multi-codepoint) to the Twemoji
    filename convention: codepoints joined by '-', variation selectors
    (FE0F) stripped unless the whole sequence is just FE0F.
    """
    cps = [format(ord(c), "x") for c in emoji_str if ord(c) != 0xFE0F]
    if not cps:
        cps = [format(ord(c), "x") for c in emoji_str]
    return "-".join(cps).upper()

def name_to_slug(name):
    """'Grinning Face' → 'grinning-face'"""
    slug = name.lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    slug = slug.strip("-")
    return slug

# Build a map: HEX_CODEPOINTS → slug
hex_to_slug = {}
for emoji_char, info in cldr.items():
    h = emoji_to_hex(emoji_char)
    slug = name_to_slug(info.get("name", h))
    hex_to_slug[h] = slug

# ── 4. Write emoji-table.def ───────────────────────────────────────────────
print("Writing emoji-table.def …")

# Collect all successfully converted codepoints
available = sorted(
    [k for k in ok if os.path.exists(os.path.join(IMGDIR, k + ".png"))],
    key=lambda x: [int(p, 16) for p in x.split("-")]
)

seen_slugs = {}   # slug → hex  (for dedup)
table_lines = []
slug_to_hex = {}  # final map used for the LaTeX document

for hex_cp in available:
    slug = hex_to_slug.get(hex_cp, hex_cp.lower())
    # Deduplicate slugs
    if slug in seen_slugs:
        slug = slug + "-" + hex_cp.lower()
    seen_slugs[slug] = hex_cp
    slug_to_hex[slug] = hex_cp
    # Both filename stem and lookup key are the slug
    table_lines.append(
        f"\\emoji@def{{{slug}}}{{{slug}}}{{\\relax}}{{}}{{}}"
    )

# After writing the table, rename PNG files from hex to slug names
print("Renaming PNG files to slug names ...")
rename_count = 0
for slug, hex_cp in slug_to_hex.items():
    src = os.path.join(IMGDIR, hex_cp + ".png")
    dst = os.path.join(IMGDIR, slug  + ".png")
    if not os.path.exists(src) or src == dst:
        continue
    if src.lower() == dst.lower():
        tmp = os.path.join(IMGDIR, "__tmp__.png")
        os.rename(src, tmp)
        os.rename(tmp, dst)
    else:
        if os.path.exists(dst):
            os.remove(dst)
        os.rename(src, dst)
    rename_count += 1
print(f"  Renamed {rename_count} files.")

with open("emoji-table.def", "w", encoding="utf-8") as f:
    f.write("%% emoji-table.def -- auto-generated by build_emoji.py\n")
    f.write("%% pdfLaTeX-compatible: uses \\emoji@def{hex}{name}{aliases}{desc}{ver}\n")
    f.write(f"%% {len(table_lines)} entries\n\n")
    f.write("\n".join(table_lines))
    f.write("\n")

print(f"  Wrote {len(table_lines)} entries to emoji-table.def.")

# ── 5. Write example-all.tex ───────────────────────────────────────────────
print("Writing example-all.tex …")

# Group by Unicode block / first codepoint range for section headings
def block_name(hex_cp):
    first = int(hex_cp.split("-")[0], 16)
    if first < 0x2000:   return "Miscellaneous Symbols (Basic)"
    if first < 0x2600:   return "Letterlike / Enclosed"
    if first < 0x2700:   return "Miscellaneous Symbols"
    if first < 0x2800:   return "Dingbats"
    if first < 0x3000:   return "Miscellaneous Technical"
    if first < 0x1F000:  return "CJK / Enclosed CJK"
    if first < 0x1F100:  return "Mahjong / Domino"
    if first < 0x1F200:  return "Enclosed Alphanumeric Supplement"
    if first < 0x1F300:  return "Enclosed Ideographic Supplement"
    if first < 0x1F400:  return "Miscellaneous Symbols and Pictographs"
    if first < 0x1F500:  return "Animals and Nature"
    if first < 0x1F600:  return "Travel and Places"
    if first < 0x1F650:  return "Emoticons (Smileys)"
    if first < 0x1F700:  return "Ornamental Dingbats"
    if first < 0x1F800:  return "Transport and Map"
    if first < 0x1F900:  return "Alchemical Symbols"
    if first < 0x1FA00:  return "Supplemental Symbols and Pictographs"
    if first < 0x1FB00:  return "Chess Symbols / Extended Pictographic"
    return "Other"

# Build sections
from collections import defaultdict
sections = defaultdict(list)
for slug, hex_cp in slug_to_hex.items():
    sections[block_name(hex_cp)].append((hex_cp, slug))

# Sort sections by first codepoint
section_order = sorted(sections.keys(),
    key=lambda s: min(int(h.split("-")[0], 16) for h, _ in sections[s]))

COLS = 8   # emoji per row in the grid

tex_lines = []
tex_lines.append(r"""\documentclass[10pt,a4paper]{article}
\pdfminorversion=7
\usepackage[margin=1.5cm]{geometry}
\usepackage{emoji}
\usepackage{array}
\usepackage{longtable}
\usepackage{booktabs}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage[hidelinks]{hyperref}

% Make emoji a bit larger in the table
\setlength{\emojidefaultsize}{1.2em}

\title{\textbf{All Twemoji Emoji}\\[0.3em]
       \large pdfLaTeX port of \texttt{emoji.sty}}
\author{}
\date{\today}

\begin{document}
\maketitle
\tableofcontents
\newpage
""")

total = 0
for sec in section_order:
    entries = sorted(sections[sec], key=lambda x: [int(p,16) for p in x[0].split("-")])
    tex_lines.append(f"\n\\section{{{sec}}}\n")
    tex_lines.append(r"\setlength{\tabcolsep}{4pt}")
    tex_lines.append(r"\renewcommand{\arraystretch}{1.6}")
    tex_lines.append(r"\begin{longtable}{" + ("cl" * COLS) + "}")
    tex_lines.append(r"\toprule")
    # header
    hdr = " & ".join([r"\textbf{Emoji} & \textbf{Name}"] * COLS)
    tex_lines.append(hdr + r" \\")
    tex_lines.append(r"\midrule")
    tex_lines.append(r"\endhead")

    row = []
    for hex_cp, slug in entries:
        safe_slug = slug.replace("_", r"\_").replace("#", r"\#").replace("&", r"\&")
        cell = f"\\emoji{{{slug}}} & \\texttt{{\\tiny {safe_slug}}}"
        row.append(cell)
        if len(row) == COLS:
            tex_lines.append(" & ".join(row) + r" \\")
            row = []
    # pad last row
    if row:
        while len(row) < COLS:
            row.append(" & ")
        tex_lines.append(" & ".join(row) + r" \\")

    tex_lines.append(r"\bottomrule")
    tex_lines.append(r"\end{longtable}")
    total += len(entries)

tex_lines.append(f"\n\\bigskip\n\\noindent Total: {total} emoji.\n")
tex_lines.append(r"\end{document}")

with open("example-all.tex", "w", encoding="utf-8") as f:
    f.write("\n".join(tex_lines))

print(f"  Wrote example-all.tex ({total} emoji across {len(section_order)} sections).")
print("Done. Run:  pdflatex example-all.tex  (twice for TOC)")
