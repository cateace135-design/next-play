#!/usr/bin/env python3
"""Headless Phase 1 demo: create project, probe, trim, export."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from nextplay.core import database as db
from nextplay.core.config import EXPORTS_DIR
from nextplay.video.ffmpeg_utils import probe_video, trim_export

def main():
    db.init_db()
    print("=== NEXT PLAY Phase 1 Demo ===\n")

    # Generate a quick test video if none provided
    test_vid = ROOT / "data" / "demo_source.mp4"
    if not test_vid.exists():
        print("Generating 8s demo video…")
        import os
        os.system(
            f'ffmpeg -y -f lavfi -i "testsrc=duration=8:size=1280x720:rate=30" '
            f'-f lavfi -i "sine=frequency=880:duration=8" '
            f'-c:v libx264 -preset ultrafast -crf 26 -c:a aac -shortest "{test_vid}" 2>/dev/null'
        )

    if not test_vid.exists():
        print("Failed to create demo video")
        return 1

    meta = probe_video(str(test_vid))
    print(f"Probed: {test_vid.name}")
    print(f"  {meta['width']}x{meta['height']} @ {meta['fps']:.1f}fps, "
          f"{meta['duration']:.2f}s, codec={meta['codec']}")

    pid = db.create_project("Demo Project", "Phase 1 automated demo")
    db.update_project_source(pid, str(test_vid))
    vid = db.add_video(pid, meta)
    print(f"Created project #{pid}, video id={vid}")

    out = EXPORTS_DIR / "demo_clip_2s-5s.mp4"
    print(f"Trimming 2.0s → 5.0s → {out}")
    result = trim_export(str(test_vid), str(out), start=2.0, end=5.0)
    clip_meta = probe_video(result)
    print(f"Exported clip duration: {clip_meta['duration']:.2f}s")

    cid = db.add_clip(pid, vid, "demo_highlight", 2.0, 5.0, result)
    print(f"Saved clip record id={cid}")
    print("\nPhase 1 core pipeline: OK")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
