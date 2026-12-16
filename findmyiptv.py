#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 FindMyIPTV contributors
# SPDX-License-Identifier: GPL-3.0-only
"""FindMyIPTV — local HLS validation and playlist export."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from tools.catalog import ROOT, collect
from tools.hls import Rejected, inspect, decode

OUTPUT = ROOT / "output"
GROUPS = list(json.loads((ROOT / "channels.json").read_text(encoding="utf8")))


def probe(item):
    try:
        return inspect(item.url)
    except Rejected as exc:
        return str(exc)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return "Connection or format error"


def verify(pair):
    item, first = pair
    latest = probe(item)
    if isinstance(latest, str):
        return latest
    if latest.sequence <= first.sequence:
        return "Stale live sequence"
    try:
        return decode(latest)
    except Rejected as exc:
        return str(exc)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return "Sampling failed"


def rank(row):
    # A stream faster than playback wins. Above that prefer detail, then speed.
    return (row["realtime"] >= 1, row["height"], row["realtime"])


def winners(results):
    best = {}
    for item, stats in results:
        if isinstance(stats, str):
            continue
        key = item.name if item.group in GROUPS else item.key
        if key not in best or rank(stats) > rank(best[key][1]):
            best[key] = item, stats

    def order(pair):
        item = pair[0]
        number = re.match(r"CCTV-(\d+)", item.name)
        return (GROUPS.index(item.group) if item.group in GROUPS else len(GROUPS),
                item.group, int(number[1]) if number else 0, item.name)
    return sorted(best.values(), key=order)


def clean(value):
    return re.sub(r'[\x00-\x1f"\x7f]', "", value)


def playlist(selected):
    lines = ["#EXTM3U"]
    for item, _ in selected:
        code = f' tvg-id="{clean(item.code)}"' if item.code else ""
        lines.extend([f'#EXTINF:-1{code} group-title="{clean(item.group)}",{clean(item.name)}',
                      item.url])
    return "\n".join(lines) + "\n"


def text_playlist(selected):
    lines = []
    previous = None
    for item, _ in selected:
        if item.group != previous:
            lines.append(f"{clean(item.group).replace(',', '，')},#genre#")
            previous = item.group
        lines.append(f"{clean(item.name).replace(',', '，')},{item.url}")
    return "\n".join(lines) + "\n"


def write_files(root, exports):
    # Stage all files before replacing any of the last successful export.
    root.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=root) as folder:
        stage = Path(folder)
        for name, content in exports.items():
            path = stage / name
            path.write_text(content, encoding="utf8")
            path.chmod(0o600)
            if (root / name).exists():
                shutil.copy2(root / name, stage / (name + ".old"))
        installed = []
        try:
            for name in exports:
                os.replace(stage / name, root / name)
                installed.append(name)
        except BaseException:
            for name in reversed(installed):
                backup = stage / (name + ".old")
                if backup.exists():
                    os.replace(backup, root / name)
                else:
                    (root / name).unlink()
            raise


def save(results, root):
    best = winners(results)
    report = dict(time=datetime.now().astimezone().isoformat(timespec="seconds"),
                  candidates=len(results), selected=len(best),
                  groups=dict(Counter(i.group for i, _ in best)),
                  rejected=dict(Counter(s for _, s in results if isinstance(s, str))),
                  channels=[dict(group=i.group, name=i.name, **stats) for i, stats in best])
    if not best:
        print("No channels passed. Previous files kept.", report["rejected"])
        return 1
    exports = {"live.m3u": playlist(best), "live.txt": text_playlist(best),
               "last-run.json": json.dumps(report, indent=2, ensure_ascii=False) + "\n"}
    target = root / "live.m3u"
    if target.exists():
        exports["previous.m3u"] = target.read_text(encoding="utf8")
    write_files(root, exports)
    print(f"Selected {len(best)} channels", report["groups"])
    print(target.resolve(), (root / "live.txt").resolve(), sep="\n")
    return 0


def scan(args):
    missing = [tool for tool in ("curl", "ffmpeg") if not shutil.which(tool)]
    if missing:
        sys.exit("Please install " + ", ".join(missing))
    print("Reading catalogs…", flush=True)
    items = collect(args)
    if not items:
        print("No candidates. Check the catalog codes, network and name filters. No files changed.")
        return 1
    print(f"Checking {len(items)} streams…", flush=True)
    with ThreadPoolExecutor(args.jobs) as pool:
        first = list(pool.map(probe, items))
    pending = [(i, r) for i, r in zip(items, first) if not isinstance(r, str)]
    results = [(i, r) for i, r in zip(items, first) if isinstance(r, str)]
    if pending:
        print(f"{len(pending)} readable. Waiting 12s to check for live updates and decode samples…", flush=True)
        time.sleep(12)
        with ThreadPoolExecutor(min(args.jobs, 4)) as pool:
            for n, ((item, _), stats) in enumerate(zip(pending, pool.map(verify, pending)), 1):
                results.append((item, stats))
                if n % 10 == 0 or n == len(pending):
                    print(f"Verified {n}/{len(pending)} · selected {len(winners(results))} channels", flush=True)
    return save(results, args.output)


def catalog_code(length):
    def parse(value):
        if not value.isascii() or not value.isalpha() or len(value) != length:
            raise argparse.ArgumentTypeError(f"expected {length} letters, e.g. {'JP' if length == 2 else 'spa'}")
        return value.lower()
    return parse


def parse_args(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("action", choices=["scan"], nargs="?", default="scan")
    cli.add_argument("--country", action="append", default=[], type=catalog_code(2),
                     help="Country/territory code, e.g. JP or BR (repeatable)")
    cli.add_argument("--language", action="append", default=[], type=catalog_code(3),
                     help="Language code, e.g. spa or fra (repeatable, combined with countries)")
    cli.add_argument("--curated", action="store_true", help="Use the Chinese and international presets")
    cli.add_argument("--group", action="append", choices=GROUPS, help="Select a preset group (repeatable)")
    cli.add_argument("--match", action="append", help="Channel name contains any of these terms (repeatable)")
    cli.add_argument("--basic", action="store_true", help="Use presets without the supplemental catalog")
    cli.add_argument("--routes", type=int, default=3, help="Max streams per station (default 3)")
    cli.add_argument("--limit", type=int, help="Max candidates (default 60, unlimited for presets)")
    cli.add_argument("--jobs", type=int, default=8, help="Concurrent probes (1–16)")
    cli.add_argument("--output", type=Path, default=OUTPUT, help="Destination directory (default output)")
    args = cli.parse_args(argv)
    if args.curated or args.group or args.basic:
        if args.country or args.language:
            cli.error("Use either country/language catalogs or preset groups")
    elif args.limit is None:
        args.limit = 60
    if not 1 <= args.jobs <= 16 or args.routes < 1 or (args.limit is not None and args.limit < 1):
        cli.error("Jobs must be 1–16. Routes and limit must be positive.")
    return args


if __name__ == "__main__":
    try:
        sys.exit(scan(parse_args()))
    except KeyboardInterrupt:
        sys.exit(130)
