# SPDX-FileCopyrightText: 2026 FindMyIPTV contributors
# SPDX-License-Identifier: GPL-3.0-only
import contextlib
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace

import findmyiptv as app
from tools import hls, catalog
from tools.catalog import Channel

ONE = Channel("新闻", "台一", "https://example.com/a")
TWO = Channel("新闻", "台一", "https://example.com/b")
LIVE = hls.Live(13, "https://example.com/part.ts", "", 4)


class CatalogTests(unittest.TestCase):
    def test_m3u_round_trip(self):
        self.assertEqual(list(catalog.entries(app.playlist([(ONE, {})]))), [ONE])

    @patch("tools.catalog.fetch")
    def test_catalog_fallback_and_filter(self, fetch):
        text = '#EXTINF:-1,CCTV1\nhttps://example.org/live/one.m3u8\n'
        fetch.side_effect = [hls.Rejected("offline")] * len(catalog.CATALOGS) + [(text.encode(), "")] * 2
        args = app.parse_args(["--group", "央视", "--match", "综合", "--routes", "1"])
        self.assertEqual(catalog.collect(args),
                         [Channel("央视", "CCTV-1综合", "https://example.org/live/one.m3u8")])
        self.assertEqual([c.args[0] for c in fetch.call_args_list], catalog.CATALOGS + catalog.EXTRA)

    def test_names_with_commas(self):
        text = '#EXTINF:-1 tvg-id="a@HD" group-title="a,b",My, TV\nhttps://example.com/abc'
        self.assertEqual(list(catalog.entries(text)), [Channel("a,b","My, TV","https://example.com/abc","a")])

    def test_catalog_config(self):
        groups = json.loads((catalog.ROOT / "channels.json").read_text(encoding="utf8"))
        self.assertEqual(len(groups), 7)
        self.assertEqual(groups["央视"]["CCTV1.cn"], "CCTV-1综合")

    def test_secondary_filter(self):
        item = Channel("", "CCTV5", "https://example.com/live/cctv5p.m3u8")
        self.assertIsNone(catalog.lookup(item, {"CCTV5.cn": ("央视", "CCTV-5体育")}, True))


class WorldwideTests(unittest.TestCase):
    def catalog(self, *stations):
        return (app.playlist([(station, {}) for station in stations]).encode(), "")

    @patch("tools.catalog.fetch")
    def test_world_default_spreads_limit_across_markets(self, fetch):
        left = Channel("News", "Hola", ONE.url, "Hola.mx")
        other = Channel("News", "Olá", TWO.url, "Ola.br")
        repeat = Channel("Music", "Otra", "https://example.com/3", "Otra.mx")
        fetch.return_value = self.catalog(left, repeat, other)
        self.assertEqual(app.parse_args([]).limit, 60)
        items = catalog.collect(app.parse_args(["--limit", "2"]))
        self.assertEqual({i.code for i in items}, {"Hola.mx", "Ola.br"})
        self.assertEqual(fetch.call_args.args[0], catalog.DIRECTORY + "index.m3u")

    @patch("tools.catalog.fetch")
    def test_country_and_language_union(self, fetch):
        jp = Channel("Music", "音楽 (720p)", ONE.url, "Music.jp")
        br = Channel("Music", "Música", TWO.url, "Music.br")
        extra = Channel("Other", "Extra", "https://example.org/3", "Extra.jp")
        fetch.side_effect = [self.catalog(jp, extra), self.catalog(br, jp)]
        opts = app.parse_args(["--country", "JP", "--language", "POR", "--country", "jp"])
        items = catalog.collect(opts)
        self.assertEqual([i.name for i in items], ["音楽", "Música", "Extra"])
        self.assertEqual([i.group for i in items], ["JP · Music", "BR · Music", "JP · Other"])
        self.assertEqual([c.args[0] for c in fetch.call_args_list],
                         [catalog.DIRECTORY + path for path in ("countries/jp.m3u", "languages/por.m3u")])

    @patch("tools.catalog.fetch")
    def test_one_catalog_fails_and_name_matches(self, fetch):
        station = Channel("News", "Télévision", ONE.url, "TV.fr")
        fetch.side_effect = [hls.Rejected("offline"), self.catalog(station, TWO)]
        opts = app.parse_args(["--country", "CA", "--country", "FR", "--match", "TÉLÉ"])
        self.assertEqual([i.name for i in catalog.collect(opts)], ["Télévision"])

    def test_shared_names_and_alternative_streams(self):
        a = Channel("US · News", "News", ONE.url, "News.us")
        b = Channel("CA · News", "News", TWO.url, "News.ca")
        c = Channel("CA · News", "News HD", "https://example.org/hd", "News.ca")
        stats = dict(height=720, realtime=2)
        best = app.winners([(a, stats), (b, stats), (c, dict(stats, height=1080))])
        self.assertEqual({x for x, _ in best}, {a, c})

    def test_invalid_catalog_codes(self):
        for args in [["--country", "USA"], ["--country", ".."], ["--language", "日語"],
                     ["--language", "a/b"], ["--country", "JP", "--group", "央视"],
                     ["--input", ONE.url], ["serve"], ["web"]]:
            with self.subTest(args=args), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                app.parse_args(args)

    def test_txt_embedded_comma(self):
        station = Channel("A,B", "Radio, TV", ONE.url)
        self.assertEqual(app.text_playlist([(station, {})]).splitlines(),
                         ["A，B,#genre#", "Radio， TV," + ONE.url])


class HLSTests(unittest.TestCase):
    @patch("tools.hls.fetch")
    def test_relative_master_and_changed_base(self, fetch):
        fetch.side_effect = [(b"#EXTM3U\n#EXT-X-STREAM-INF:RESOLUTION=1280x720\nsub/l.m3u8", ONE.url),
                             (b"#EXTM3U\n#EXT-X-MEDIA-SEQUENCE:12\n#EXTINF:3,\na.ts\n#EXTINF:4,\npart.ts", TWO.url)]
        self.assertEqual(hls.inspect(ONE.url), LIVE)
        self.assertEqual(fetch.call_args.args[0], "https://example.com/sub/l.m3u8")

    @patch("tools.hls.fetch")
    def test_skip_vod_html_and_encrypted(self, fetch):
        for extra in [b"#EXT-X-ENDLIST", b"#EXT-X-KEY:METHOD=AES-128", b"#EXT-X-BYTERANGE:4"]:
            fetch.return_value = (b"#EXTM3U\n#EXT-X-MEDIA-SEQUENCE:7\n#EXTINF:3,\na.ts\n"+extra, ONE.url)
            with self.assertRaises(hls.Rejected):
                hls.inspect(ONE.url)
        fetch.return_value = b"<html/>", ONE.url
        with self.assertRaises(hls.Rejected):
            hls.inspect(ONE.url)

    @patch("findmyiptv.probe", return_value=LIVE)
    def test_stale(self, probe):
        self.assertEqual(app.verify((ONE, LIVE)), "Stale live sequence")

    def test_reject_private_and_non_http(self):
        for url in ["https://127.0.0.1/", "http://[::1]/", "file:///etc/hosts", "http://10.0.0.1/"]:
            with self.assertRaises(hls.Rejected):
                hls.destination(url)

    @patch("tools.hls.subprocess.run")
    def test_redirect_to_private(self, run):
        run.return_value = SimpleNamespace(returncode=0, stdout=b"\n302 http://127.0.0.1/private")
        with self.assertRaises(hls.Rejected):
            hls.fetch("https://1.1.1.1/")
        self.assertEqual(run.call_count, 1)

    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg required")
    def test_generated_media(self):
        cmd = ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=320x240:rate=25",
               "-f", "lavfi", "-i", "sine", "-t", "2", "-c:v", "mpeg2video", "-c:a", "mp2",
               "-f", "mpegts", "pipe:1"]
        data = subprocess.check_output(cmd)
        with patch("tools.hls.fetch", return_value=(data, ONE.url)):
            self.assertEqual(hls.decode(LIVE)["height"], 240)
        with patch("tools.hls.fetch", return_value=(b"bogus", ONE.url)):
            with self.assertRaises(hls.Rejected):
                hls.decode(LIVE)


class ExportTests(unittest.TestCase):
    def test_realtime_wins(self):
        rows = [(ONE, dict(height=1080, realtime=.5)), (TWO, dict(height=720, realtime=2))]
        self.assertEqual(app.winners(rows), [rows[1]])

    def test_failed_run_preserves_last_success(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            stats = dict(height=720, realtime=3)
            app.save([(ONE, stats)], root)
            app.save([(TWO, stats)], root)
            self.assertEqual(app.save([(ONE, "超时")], root), 1)
            self.assertIn(TWO.url, (root/"live.m3u").read_text(encoding="utf8"))
            self.assertIn(ONE.url, (root/"previous.m3u").read_text(encoding="utf8"))
            self.assertNotIn(ONE.url, (root/"last-run.json").read_text(encoding="utf8"))

    def test_write_error_restores_export(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            stats = dict(height=720, realtime=3)
            app.save([(ONE, stats)], root)
            before = {p.name: p.read_bytes() for p in root.iterdir()}
            replace = os.replace

            def fail_report(src, dest):
                if Path(src).name == "last-run.json":
                    raise OSError("disk")
                replace(src, dest)

            with patch("findmyiptv.os.replace", side_effect=fail_report), self.assertRaises(OSError):
                app.save([(TWO, stats)], root)
            self.assertEqual({p.name: p.read_bytes() for p in root.iterdir()}, before)

    def test_cli_pipeline(self):
        with tempfile.TemporaryDirectory() as folder:
            args = SimpleNamespace(output=Path(folder), jobs=1, limit=2)
            low = dict(height=480, realtime=3)
            high = dict(height=1080, realtime=2)
            with patch("findmyiptv.shutil.which", return_value="installed"), \
                    patch("findmyiptv.collect", return_value=[ONE, TWO]), \
                    patch("findmyiptv.probe", return_value=LIVE), \
                    patch("findmyiptv.time.sleep"), \
                    patch("findmyiptv.verify", side_effect=[low, high]):
                self.assertEqual(app.scan(args), 0)
            data = (args.output / "live.m3u").read_text(encoding="utf8")
            self.assertEqual(list(catalog.entries(data)), [TWO])


if __name__ == "__main__":
    unittest.main()
