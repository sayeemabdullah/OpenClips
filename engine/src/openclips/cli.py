"""`openclips scan VIDEO`: find the highlight moments and optionally export them.

With --json, every line on stdout is one JSON object. This is what the app
window reads:
  {"type": "progress", "value": 0.42}
  {"type": "moment", "start": 94.0, "end": 103.0, "label": "kill", "score": 5.0, "file": null}
  {"type": "done", "count": 1}
"""

import argparse
import json
import sys
from pathlib import Path

from openclips.moments import build_moments, clip_filename
from openclips.packs import PACKS
from openclips.packs.freefire.pack import NoHudFound
from openclips.video import cut, loudness, probe


def _mmss(t: float) -> str:
    return f"{int(t // 60)}:{int(t % 60):02d}"


def _scan(args: argparse.Namespace) -> int:
    try:
        info = probe(args.video)
    except ValueError:
        print(f"Can't read {args.video}.", file=sys.stderr)
        return 1

    last = [-1]

    def progress(value: float) -> None:
        pct = int(value * 100)
        if args.json and pct > last[0]:
            last[0] = pct
            print(json.dumps({"type": "progress", "value": round(value, 2)}), flush=True)

    pack = PACKS[args.pack]()
    try:
        events = pack.find_events(args.video, progress)
    except NoHudFound:
        print("No Free Fire HUD found in this video.", file=sys.stderr)
        return 2

    moments = build_moments(events, loudness(args.video), info.duration)
    out = Path(args.out or f"openclips-{Path(args.video).stem}")
    taken: set[str] = set()
    if args.export and moments:
        out.mkdir(parents=True, exist_ok=True)

    if not args.json:
        print(f"{len(moments)} moments found.")
    for rank, m in enumerate(moments, 1):
        name = None
        if args.export:
            name = clip_filename(Path(args.video).stem, m, taken)
            cut(args.video, m.start, m.end, str(out / name))
        if args.json:
            print(json.dumps({"type": "moment", "start": m.start, "end": m.end,
                              "label": m.label, "score": round(m.score, 2), "file": name}),
                  flush=True)
        else:
            print(f"  #{rank:<3} {_mmss(m.start)}-{_mmss(m.end):<6} {m.end - m.start:>4.0f}s  "
                  f"{m.label:<15} score {m.score:.1f}" + (f"  -> {out / name}" if name else ""))
    if args.json:
        print(json.dumps({"type": "done", "count": len(moments)}), flush=True)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="openclips",
                                     description="Turn long videos into highlight clips.")
    sub = parser.add_subparsers(dest="command", required=True)
    scan = sub.add_parser("scan", help="find the highlight moments in a video")
    scan.add_argument("video")
    scan.add_argument("--pack", default="freefire", choices=sorted(PACKS))
    scan.add_argument("--out", help="folder for exported clips (default: ./openclips-<video>)")
    scan.add_argument("--export", action="store_true", help="cut every moment into a clip")
    scan.add_argument("--json", action="store_true", help="one JSON object per line")
    args = parser.parse_args(argv)
    return _scan(args)


if __name__ == "__main__":
    sys.exit(main())
