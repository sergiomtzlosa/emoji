#!/usr/bin/env python3
"""
rename_emoji.py
---------------
1. Parse emoji-table.def to build hex -> slug mapping.
2. Rename every emoji-images/<HEX>.png  to  emoji-images/<slug>.png.
   Uses a temp-name intermediate step to handle macOS case-insensitive FS.
3. Rewrite emoji-table.def so that #1 (the filename stem) is now the slug.
"""

import os
import re

IMGDIR   = "emoji-images"
TABLEDEF = "emoji-table.def"

# ── 1. Parse the table ───────────────────────────────────────────────────────
# Line format:  \emoji@def{HEX}{slug}{\relax}{}{}
pattern = re.compile(r'\\emoji@def\{([^}]+)\}\{([^}]+)\}')

entries = []
with open(TABLEDEF, encoding="utf-8") as f:
    for line in f:
        m = pattern.search(line)
        if m:
            hex_cp = m.group(1)
            slug   = m.group(2)
            # Skip lines where the first arg is already a slug (already renamed)
            # A hex codepoint contains only [0-9A-Fa-f-], a slug may contain
            # letters beyond a-f.  Simple heuristic: if hex_cp == slug, skip.
            entries.append((hex_cp, slug))

print(f"Parsed {len(entries)} entries from {TABLEDEF}.")

# ── 2. Rename PNG files ──────────────────────────────────────────────────────
renamed  = 0
skipped  = 0
missing  = 0

for hex_cp, slug in entries:
    # If already rewritten (hex_cp == slug), the file is already named correctly
    if hex_cp == slug:
        skipped += 1
        continue

    src = os.path.join(IMGDIR, hex_cp + ".png")
    dst = os.path.join(IMGDIR, slug  + ".png")

    if not os.path.exists(src):
        if os.path.exists(dst):
            skipped += 1   # already renamed in a previous run
        else:
            print(f"  MISSING: {src}")
            missing += 1
        continue

    if src.lower() == dst.lower() and src != dst:
        # Same path on case-insensitive FS — rename via temp
        tmp = os.path.join(IMGDIR, "__tmp_rename__.png")
        os.rename(src, tmp)
        os.rename(tmp, dst)
    else:
        if os.path.exists(dst):
            os.remove(dst)
        os.rename(src, dst)

    renamed += 1

print(f"  Renamed: {renamed}   Already done: {skipped}   Missing: {missing}")

# ── 3. Rewrite emoji-table.def ───────────────────────────────────────────────
new_lines = []
with open(TABLEDEF, encoding="utf-8") as f:
    for line in f:
        m = pattern.search(line)
        if m:
            hex_cp = m.group(1)
            slug   = m.group(2)
            if hex_cp != slug:
                line = line.replace(
                    f"\\emoji@def{{{hex_cp}}}{{{slug}}}",
                    f"\\emoji@def{{{slug}}}{{{slug}}}"
                )
        new_lines.append(line)

with open(TABLEDEF, "w", encoding="utf-8") as f:
    f.writelines(new_lines)

print(f"Rewrote {TABLEDEF}: filename stem is now the slug name.")
print("Done.")
