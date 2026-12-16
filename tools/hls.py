# SPDX-FileCopyrightText: 2026 FindMyIPTV contributors
# SPDX-License-Identifier: GPL-3.0-only
"""Read public HLS playlists and decode a bounded sample without giving FFmpeg a URL."""
import ipaddress
import math
import os
import re
import socket
import subprocess
import time
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit

MIB = 1024 * 1024


class Rejected(Exception):
    pass


def destination(url):
    parts = urlsplit(url)
    if (parts.scheme not in {"http", "https"} or not parts.hostname or
            parts.username is not None or re.search(r'[\s\\\x00-\x1f\x7f]', url)):
        raise Rejected("Invalid URL")
    host = parts.hostname
    if not re.fullmatch(r"[a-zA-Z0-9.:-]+", host):
        raise Rejected("Invalid hostname")
    if parts.port == 0:
        raise Rejected("Invalid port")
    port = parts.port or (443 if parts.scheme == "https" else 80)
    answers = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    if not answers:
        raise Rejected("DNS")
    ips = [ipaddress.ip_address(r[4][0]) for r in answers]
    if any(not ip.is_global or ip.is_multicast or ip.is_reserved for ip in ips):
        raise Rejected("Non-public address")
    # Pin the resolved address, including on every redirect. Prefer IPv4 on dual stack.
    ip = min(ips, key=lambda addr: addr.version)
    if ':' in host:
        return []
    value = f"[{ip}]" if ip.version == 6 else str(ip)
    return ["--resolve", f"{host}:{port}:{value}"]


def fetch(url, limit=MIB, timeout=9):
    deadline = time.monotonic() + timeout
    for _ in range(5):
        pin = destination(url)
        remaining = deadline - time.monotonic()
        if remaining < 0.1:
            raise Rejected("Timeout")
        cmd = ["curl", "-q", "-gsS", "--noproxy", "*", "--proto", "=http,https",
               "--connect-timeout", "4", "--max-time", str(round(remaining, 2)),
               "--max-filesize", str(limit), *pin, "-w", "\n%{http_code} %{redirect_url}", url]
        res = subprocess.run(cmd, capture_output=True, timeout=remaining + 1)
        if res.returncode:
            raise Rejected({28: "Timeout", 63: "Size limit exceeded"}.get(res.returncode, f"curl {res.returncode}"))
        data, _, tail = res.stdout.rpartition(b"\n")
        status, _, location = tail.decode().partition(" ")
        if status in ("301", "302", "303", "307", "308") and location:
            url = urljoin(url, location)
            continue
        if status != "200":
            raise Rejected(f"HTTP {status}")
        if len(data) > limit:
            raise Rejected("Size limit exceeded")
        return data, url
    raise Rejected("Too many redirects")


@dataclass(frozen=True)
class Live:
    sequence: int
    segment: str
    init: str
    duration: float


def inspect(url):
    for _ in range(3):
        data, base = fetch(url)
        raw = data.decode("utf-8-sig", "replace").strip()
        if not raw.startswith("#EXTM3U") or "#EXT-X-ENDLIST" in raw:
            raise Rejected("Not live HLS")
        lines = [s.strip() for s in raw.splitlines() if s.strip()]
        variants = []
        for meta, uri in zip(lines, lines[1:]):
            if meta.startswith("#EXT-X-STREAM-INF:") and not uri.startswith("#"):
                size = re.search(r'RESOLUTION=\d+x(\d+)', meta)
                height = int(size[1]) if size else 0
                variants.append((height, uri))
        if not variants:
            break
        # Test one rendition, keeping the original (possibly adaptive) URL for the player.
        _, path = max(variants, key=lambda pair: pair[0] if pair[0] <= 1080 else -pair[0])
        url = urljoin(base, path)
    seq = re.search(r'^#EXT-X-MEDIA-SEQUENCE:\s*(\d+)', raw, re.M)
    lengths = re.findall(r'^#EXTINF:([\d.]+)', raw, re.M)
    paths = [s for s in lines if not s.startswith("#")]
    if not seq or not paths or len(paths) != len(lengths):
        raise Rejected("Missing sequence or segments")
    if "#EXT-X-BYTERANGE" in raw or re.search(r'#EXT-X-KEY:METHOD=(?!NONE)', raw):
        raise Rejected("Unsupported encryption or byte range")
    init = re.findall(r'#EXT-X-MAP:.*?URI="([^"]+)"', raw)
    duration = float(lengths[-1])
    if not math.isfinite(duration) or not 0 < duration <= 3600:
        raise Rejected("Invalid segment duration")
    return Live(int(seq[1]) + len(paths) - 1, urljoin(base, paths[-1]),
                urljoin(base, init[-1]) if init else "", duration)


def decode(live):
    start = time.monotonic()
    data = fetch(live.init)[0] if live.init else b""
    data += fetch(live.segment, 12 * MIB, 13)[0]
    elapsed = time.monotonic() - start
    fmt = "mov" if live.init else "mpegts"
    cmd = ["ffmpeg", "-nostdin", "-hide_banner", "-v", "info", "-protocol_whitelist", "pipe",
           "-threads", "2", "-f", fmt, "-i", "pipe:0", "-map", "0:v:0", "-map", "0:a:0",
           "-t", "5", "-f", "null", "-"]
    result = subprocess.run(cmd, input=data, capture_output=True, timeout=15,
                            env={**os.environ, "LC_ALL": "C"})
    log = result.stderr.decode(errors="replace")
    video = re.search(r'Video: (\w+).*? (\d{2,5})x(\d{2,5})\b', log)
    audio = re.search(r'Audio: (\w+)', log)
    frames = re.findall(r'frame=\s*(\d+)', log)
    out = re.search(r'video:\s*(\d+)\w+ audio:\s*(\d+)\w+', log)
    if (result.returncode or not video or not audio or not frames or int(frames[-1]) < 12
            or not out or min(map(int, out.groups())) < 1):
        raise Rejected("Audio/video decoding failed")
    return dict(width=int(video[2]), height=int(video[3]), video=video[1], audio=audio[1],
                frames=int(frames[-1]), seconds=round(elapsed, 3),
                realtime=round(live.duration / max(elapsed, .001), 2))
