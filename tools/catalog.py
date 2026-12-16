# SPDX-FileCopyrightText: 2026 FindMyIPTV contributors
# SPDX-License-Identifier: GPL-3.0-only
"""Build a bounded shortlist by stable channel ID or explicit channel name."""
import json
import re
import subprocess
from collections import Counter, defaultdict, deque
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit

from .hls import fetch, MIB, Rejected

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = "https://iptv-org.github.io/iptv/"
BACKUP = "https://raw.githubusercontent.com/best-fan/iptv-sources/main/"
CATALOGS = [DIRECTORY + p + ".m3u" for p in
            ("countries/cn", "countries/hk", "countries/mo", "countries/tw",
             "languages/zho", "languages/eng")]
EXTRA = [BACKUP + p + ".m3u8" for p in ("cn_cctv", "cn_province")]


@dataclass(frozen=True)
class Channel:
    group: str
    name: str
    url: str
    code: str = ""

    @property
    def key(self):
        # Unrelated stations can share a display name across borders.
        return ("id", self.code) if self.code else ("label", self.group, self.name.casefold())


def entries(text):
    meta = ""
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("#EXTINF:"):
            meta = line
        elif line and not line.startswith("#"):
            if meta and line.startswith(("http://", "https://")) and not re.search(r'[\s|<>"]', line):
                attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', meta))
                yield Channel(attrs.get("group-title") or "Other", re.split(r',(?=(?:[^"]*"[^"]*")*[^"]*$)', meta, maxsplit=1)[-1].strip(),
                              line, attrs.get("tvg-id", "").split("@")[0])
            meta = ""


def lookup(item, labels, secondary):
    if not secondary:
        return labels.get(item.code)
    # Ignore numbered hotel endpoints and unknown categories in the secondary directory.
    path = urlsplit(item.url).path
    if not path.startswith(("/live/", "/gitv_live/", "/play/", "/720p/", "/1080p/")):
        return None
    if re.fullmatch(r'[\u4e00-\u9fff]{2,5}卫视', item.name):
        return ("卫视", item.name)
    found = re.fullmatch(r"CCTV-?(\d{1,2})(\+)?", item.name)
    if not found or ('5p.' in path and not found[2]):
        return None
    suffix = "Plus" if found[2] else ("Asia" if found[1] == "4" else "")
    return labels.get(f"CCTV{found[1]}{suffix}.cn")


def curated(args):
    groups = json.loads((ROOT / "channels.json").read_text(encoding="utf8"))
    labels = {k: (g, name) for g, mapping in groups.items() for k, name in mapping.items()}
    sources = CATALOGS + ([] if args.basic else EXTRA)
    items = []
    for source in sources:
        try:
            raw = fetch(source, 8 * MIB, 20)[0]
            for item in entries(raw.decode("utf-8-sig", "replace")):
                try:
                    pair = lookup(item, labels, source in EXTRA)
                except ValueError:
                    continue
                if not pair:
                    continue
                item = Channel(*pair, item.url, item.code if source in CATALOGS else "")
                if args.group and item.group not in args.group:
                    continue
                items.append(item)
        except (OSError, ValueError, Rejected, subprocess.TimeoutExpired) as exc:
            print(f"Skipping {source.rsplit('/', 1)[-1]} ({type(exc).__name__})", flush=True)
    return items


def worldwide(countries, languages):
    paths = [f"countries/{c}.m3u" for c in countries]
    paths += [f"languages/{lang}.m3u" for lang in languages]
    buckets = defaultdict(deque)
    for path in dict.fromkeys(paths or ["index.m3u"]):
        try:
            raw = fetch(DIRECTORY + path, 8 * MIB, 20)[0]
        except (OSError, ValueError, Rejected, subprocess.TimeoutExpired) as exc:
            print(f"Skipping {path} ({exc})", flush=True)
            continue
        for item in entries(raw.decode("utf-8-sig", "replace")):
            # Keep native names and categories. The suffix identifies the station's market.
            suffix = item.code.rpartition(".")[2]
            market = suffix.upper() if re.fullmatch("[a-zA-Z]{2}", suffix) else ""
            group = f"{market} · {item.group}" if market else item.group
            name = re.sub(r"\s*\(\d{2,4}p\)(?=\s*\[|$)", "", item.name).strip()
            if name:
                bucket = path if paths else market
                buckets[bucket].append(Channel(group, name, item.url, item.code))

    # Give each selected catalog a turn. A stable mix avoids alphabetic bias
    # when the worldwide index is sampled with a small limit.
    if not paths:
        buckets = dict(sorted(buckets.items(), key=lambda pair: sha256(pair[0].encode()).digest()))
    active = deque(buckets.values())
    while active:
        batch = active.popleft()
        yield batch.popleft()
        if batch:
            active.append(batch)


def collect(args):
    preset = args.group or args.curated or args.basic
    source = curated(args) if preset else worldwide(args.country, args.language)
    seen, counts, items = set(), Counter(), []
    for item in source:
        if args.match and not any(q.casefold() in item.name.casefold() for q in args.match):
            continue
        key = item.name if preset else item.key
        if item.url in seen or counts[key] >= args.routes:
            continue
        seen.add(item.url)
        counts[key] += 1
        items.append(item)
        if len(items) == args.limit:
            break
    return items
