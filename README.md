# FindMyIPTV Community

**Find live TV that works on your network.** Choose a country or language and get a playlist for VLC or your TV. FindMyIPTV checks audio and video and removes duplicate channels.

[简体中文](README.zh-CN.md) · [Download ZIP](https://github.com/flyingbearmt/FindMyIPTV-Community/archive/refs/heads/main.zip) · [GPL-3.0-only](LICENSE)

## Ask an AI assistant

Paste this into Codex or Claude Code on a computer connected to the same network as your TV. Change **Japan** to any country or language.

```text
Use https://github.com/flyingbearmt/FindMyIPTV-Community on this computer.
Follow PROMPT.md to test up to 30 streams on my network.
My preferred country or language is Japan.
Save M3U and TXT locally and tell me where to find them.
```

[More prompts in English, Spanish and Chinese](PROMPT.md)

## Run it yourself

Install Python 3.10+, curl 8.4+ and FFmpeg. Unzip the download and open the project folder.

| Platform | Quick start |
| --- | --- |
| Mac | Double-click **Scan.command**. Type `JP` for Japan, `spa` for Spanish, or press Enter for a worldwide sample. |
| Windows | `py -3 findmyiptv.py --country JP` |
| Linux or macOS terminal | `python3 findmyiptv.py --country JP` |

Swap `--country JP` for `--language spa` or omit it to sample up to 60 streams worldwide. [Browse country and language codes](https://github.com/iptv-org/iptv/blob/master/PLAYLISTS.md).

## Watch

Open **`output/live.m3u`** in VLC or import it into your TV player. **`output/live.txt`** is also available. You can close FindMyIPTV after the scan. To update, scan again and reimport the file.

Scans can use hundreds of MB. Only access channels you have permission to watch.
