# FindMyIPTV Community

**Find live TV by country or language. Test it on your own network. Take the playlist with you.**

[简体中文](README.zh-CN.md) · [AI prompts](PROMPT.md) · [Country & language codes](https://github.com/iptv-org/iptv/blob/master/PLAYLISTS.md) · [GPLv3](LICENSE)

FindMyIPTV checks public HLS streams from [iptv-org](https://github.com/iptv-org/iptv) and saves the channels that pass to **M3U and TXT**. No account, token, web server or background process is needed.

## Get started

1. [Download the ZIP](https://github.com/flyingbearmt/FindMyIPTV-Community/archive/refs/heads/main.zip) and extract it. Connect to the network where you watch TV.
2. Install **Python 3.10+**, **curl 8.4+** and **FFmpeg** on your PATH. Python uses only the standard library. On a Mac with Homebrew, run `brew install python curl ffmpeg` for missing tools.
3. On macOS, double-click **Scan.command** and type a country code such as `BR`, a language code such as `spa`, or press Enter for a worldwide sample. On any platform, open a terminal in the extracted folder and use one of the commands below. On Windows, replace `python3` with `py -3`.
4. Open **`output/live.m3u`** in VLC or copy it to a TV player that supports file import. For players that use grouped text, choose **`output/live.txt`**. Rerun the command and import the new file to refresh your channels.

## Choose your channels

| Goal | Command |
| --- | --- |
| Sample 20 streams worldwide | `python3 findmyiptv.py --limit 20` |
| Japan | `python3 findmyiptv.py --country JP` |
| Brazil and Portugal | `python3 findmyiptv.py --country BR --country PT` |
| Spanish across countries | `python3 findmyiptv.py --language spa` |
| French and Arabic | `python3 findmyiptv.py --language fra --language ara` |
| US stations with “News” in the name | `python3 findmyiptv.py --country US --match News` |
| Save a separate Canadian list | `python3 findmyiptv.py --country CA --output output/ca` |

The default scan samples **up to 60 candidate streams** across markets. Use `--limit` to adjust it. Country and language flags combine catalogs, so `--country MX --language spa` includes both the Mexican catalog and Spanish-language channels elsewhere. Repeat `--match` to accept any of several name fragments. The codes come from the [upstream catalog](https://github.com/iptv-org/iptv/blob/master/PLAYLISTS.md). Availability depends on the provider and your network.

The original Chinese and international [presets](channels.json) are available with `--curated` or `--group 央视 --group 卫视`. Presets also use [best-fan](https://github.com/best-fan/iptv-sources) unless you use `--basic`. They have no default overall limit and run separately from country and language searches.

## Ask a local AI assistant

> Use https://github.com/flyingbearmt/FindMyIPTV-Community on this computer. Read PROMPT.md, check dependencies, and test up to 30 streams from Brazil and Portugal on my network. Save both formats to output/pt, verify the counts and tell me the file paths and exact command to run again. Keep all results local.

[More prompts in English, Spanish and Chinese](PROMPT.md)

## How it works

The tool removes duplicate URLs and checks up to three routes per station by default. It checks that the live media sequence advances, then pipes a sample into FFmpeg to verify audio and at least 12 video frames. When several routes pass, it favors real-time throughput, then resolution and speed. The global catalog uses station IDs to distinguish channels with identical names.

- **Nothing passed?** Check the code and the terminal errors. Try a different catalog, a broader name filter or a larger limit. Encrypted, byte-range and non-live streams are skipped.
- **Need your old playlist?** The last successful M3U is backed up as `previous.m3u` on the next successful export. A failed scan keeps existing files. See `last-run.json` for the latest successful measurements.
- **TV playback differs?** A short check cannot guarantee long-term availability or support for every codec. Retest on the same network as the player.

Live scans download media samples and may use hundreds of MB. Third-party hosts can see your IP address. Only use content you are authorized to access. Keep exports and reports private. Third-party catalogs and media have their own terms.

## License

Copyright © 2026 FindMyIPTV contributors. FindMyIPTV Community is distributed under the [GNU General Public License, version 3 only](LICENSE) (`GPL-3.0-only`), without warranty.

For development, run `python3 -m unittest discover -s tests -v`. Unit tests use offline synthetic fixtures.
