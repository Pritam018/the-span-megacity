"""Turn the workflow inputs into a job matrix. Reads EVENT, QUALITY, SHOTS from the environment."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from scene.timing import FPS, LENGTHS, start

PER_JOB = {"preview": 40, "final": 16, "ultra": 8}   # keeps every job far below the 6 h limit


def plan(event, quality, shots):
    if event == "pull_request":   # smoke test: one still per shot, plus one timed 1080p frame
        mids = ",".join(str(start(i) + n // 2) for i, n in enumerate(LENGTHS))
        return [{"name": "frames-000", "frames": mids, "quality": "draft"},
                {"name": "timing", "frames": "828", "quality": "final"}], 2, len(LENGTHS)
    quality = quality or "preview"
    step = 2 if quality == "preview" else 1
    if shots.strip().lower() in ("", "all"):
        picked = range(len(LENGTHS))
    else:
        picked = sorted({int(s) - 1 for s in shots.split(",")})
        if not all(0 <= i < len(LENGTHS) for i in picked):
            raise SystemExit("shot numbers run from 1 to %d" % len(LENGTHS))
    frames = [f for i in picked for f in range(start(i), start(i) + LENGTHS[i], step)]
    per = PER_JOB[quality]
    jobs = [{"name": "frames-%03d" % (k // per), "frames": ",".join(map(str, frames[k:k + per])),
             "quality": quality} for k in range(0, len(frames), per)]
    return jobs, FPS // step, len(frames)


if __name__ == "__main__":
    jobs, fps, expected = plan(os.environ.get("EVENT", ""), os.environ.get("QUALITY", ""),
                               os.environ.get("SHOTS", "all"))
    print("matrix=" + json.dumps(jobs))
    print("fps=%d" % fps)
    print("expected=%d" % expected)
