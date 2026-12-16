# FindMyIPTV Community

**找出在你家网络上能看的直播频道。** 选好地区或语言，程序会在本机试播音视频、去重，生成可导入 VLC 或电视播放器的频道列表。

[English](README.md) · [下载 ZIP](https://github.com/flyingbearmt/FindMyIPTV-Community/archive/refs/heads/main.zip) · [GPL-3.0-only](LICENSE)

## 交给 AI

把下面这段话复制给能操作本机终端的 Codex 或 Claude Code。把「日本」换成你想看的地区或语言即可。

```text
请在这台电脑上使用 https://github.com/flyingbearmt/FindMyIPTV-Community
按 PROMPT.md 在当前网络实测日本频道，最多检测 30 条线路。
把 M3U 和 TXT 保存在本机，告诉我文件在哪里。
```

[更多提示词，包括央视、卫视和港澳台](PROMPT.md#中文提示词)

## 自己运行

解压下载的文件，装好 Python 3.10+、curl 8.4+ 和 FFmpeg。电脑连到和电视相同的网络，在项目目录里任选一种方式启动。

| 平台 | 操作 |
| --- | --- |
| Mac | 双击 **Scan.command**。输入 `JP` 找日本频道，`spa` 找西语频道，`*` 选中文与国际精选，直接回车则从全球抽样。 |
| Windows | `py -3 findmyiptv.py --country JP` |
| Linux 或 macOS 终端 | `python3 findmyiptv.py --country JP` |

把 `--country JP` 换成 `--language spa` 可按语言找台，去掉参数则从全球抽测最多 60 条线路。[查看地区和语言代码](https://github.com/iptv-org/iptv/blob/master/PLAYLISTS.md)。

## 播放和更新

用 VLC 打开 **`output/live.m3u`**，或把它导入电视播放器。需要 TXT 格式时选 **`output/live.txt`**。扫描结束即可退出，下次更新时重新扫描并导入新文件。

检测可能消耗数百 MB 流量。请只访问你有权观看的频道。
