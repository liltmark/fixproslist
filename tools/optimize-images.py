#!/usr/bin/env python3
"""
optimize-images.py — compress site images in place (same URLs, no HTML change).

Targets: blog/*.jpg|png and assets/*-poster.jpg. Resizes to max width 1200px
and re-encodes JPEG quality stepping down until <= 150 KB where possible.
Originals are not kept in the repo — run on a clean checkout / after a commit
so git history is the backup.

RUN (from repo root):  python3 tools/optimize-images.py [--dry-run]
Requires Pillow.
"""
import argparse
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_BYTES = 150 * 1024
MAX_WIDTH = 1200


def targets():
    out = []
    for sub in ("blog", "assets"):
        d = os.path.join(ROOT, sub)
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if fn.lower().endswith((".jpg", ".jpeg", ".png")):
                out.append(os.path.join(d, fn))
    return out


def optimize(path, dry_run=False):
    from PIL import Image
    before = os.path.getsize(path)
    if before <= MAX_BYTES:
        return before, before, "ok"
    im = Image.open(path)
    im = im.convert("RGB")
    if im.width > MAX_WIDTH:
        im = im.resize((MAX_WIDTH, round(im.height * MAX_WIDTH / im.width)),
                       Image.LANCZOS)
    data = None
    for quality in (82, 76, 70, 64, 58, 52):
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=quality, optimize=True, progressive=True)
        data = buf.getvalue()
        if len(data) <= MAX_BYTES:
            break
    if data is None or len(data) >= before:
        return before, before, "kept-original"
    if not dry_run:
        with open(path, "wb") as f:
            f.write(data)
    return before, len(data), "compressed"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    total_before = total_after = changed = 0
    for path in targets():
        before, after, status = optimize(path, args.dry_run)
        total_before += before
        total_after += after
        if status == "compressed":
            changed += 1
            print(f"{os.path.relpath(path, ROOT)}: {before//1024} KB -> {after//1024} KB")
    print(f"images: {changed} compressed, total {total_before/1048576:.2f} MB -> "
          f"{total_after/1048576:.2f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
