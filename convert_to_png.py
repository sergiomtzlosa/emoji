#!/usr/bin/env python3
import subprocess, os
from concurrent.futures import ThreadPoolExecutor, as_completed

IMGDIR = "emoji-images"
svgs = [f for f in os.listdir(IMGDIR) if f.endswith(".svg")]
print(f"Converting {len(svgs)} SVGs to PNG ...")

def convert(fname):
    stem = fname[:-4]
    src  = os.path.join(IMGDIR, fname)
    dst  = os.path.join(IMGDIR, stem + ".png")
    if os.path.exists(dst):
        return stem, "cached"
    try:
        subprocess.run(
            ["rsvg-convert", "-w", "128", "-h", "128", "-o", dst, src],
            check=True, capture_output=True
        )
        return stem, "ok"
    except subprocess.CalledProcessError as e:
        return stem, "error: " + e.stderr.decode()[:60]

results = {}
with ThreadPoolExecutor(max_workers=16) as ex:
    futures = {ex.submit(convert, f): f for f in svgs}
    done = 0
    for fut in as_completed(futures):
        stem, status = fut.result()
        results[stem] = status
        done += 1
        if done % 500 == 0 or done == len(svgs):
            print("  %d/%d ..." % (done, len(svgs)))

ok  = sum(1 for v in results.values() if v in ("ok", "cached"))
err = [(k, v) for k, v in results.items() if v not in ("ok", "cached")]
print("  OK: %d   Errors: %d" % (ok, len(err)))
if err:
    print("  First errors:", err[:5])
