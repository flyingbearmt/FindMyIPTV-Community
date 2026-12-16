# FindMyIPTV Community

在你看电视的网络上试播，生成一份能导入播放器的频道列表。扫描结束，程序自动退出。

[复制 AI 提示词](PROMPT.md) · [手动运行](#手动运行) · [English](README.md) · [GPLv3](LICENSE)

## 交给 AI

把下面这段话发给能操作你电脑终端的 Codex 或 Claude Code。无需账号、GitHub Token 或自备直播地址。

> 请在我这台电脑上使用 https://github.com/flyingbearmt/FindMyIPTV-Community ，如果本地已有项目就直接使用。阅读 PROMPT.md，检查依赖，用当前网络实测日本和巴西两个目录，最多检测 30 条线路，按频道择优去重。生成 M3U 和 TXT，告诉我文件在哪、每组有几个频道、下次如何更新。播放地址和报告只留在本机。

想只看新闻、控制流量、换网络重测或排查失败？[更多可直接复制的提示词](PROMPT.md)。

## 手动运行

1. 电脑连到平时看电视的网络。准备 **Python 3.10+、curl 8.4+、FFmpeg**，确保它们可以在终端运行。Python 只用标准库。已有 Homebrew 的 Mac 可用 `brew install python curl ffmpeg` 补齐依赖。
2. [下载 ZIP](https://github.com/flyingbearmt/FindMyIPTV-Community/archive/refs/heads/main.zip) 并解压。Mac 双击 **Scan.command**，输入地区代码（如 JP）、语言代码（如 spa），或按回车全球抽样。输入 `*` 可选原有中文与国际精选。成功后 Finder 会选中列表。也可以在解压后的目录打开终端运行下方命令。
3. 等终端显示「Selected」。用 VLC 打开 **`output/live.m3u`**，或将文件复制到支持本地导入的电视播放器。需要分组 TXT 的播放器可用 **`output/live.txt`**。
4. 频道失效或换网络时，重新双击或重跑原命令，再把新文件导入播放器。播放时无需运行本工具。

```sh
# macOS / Linux，默认从全球目录跨地区抽样，最多 60 条候选
python3 findmyiptv.py scan

# Windows PowerShell
py -3 findmyiptv.py scan
```

检测可能耗时几分钟，消耗数百 MB 或更多流量。第一次可以先小范围试用。

```sh
# 最多测试 20 条候选线路，另存到试用目录
python3 findmyiptv.py --limit 20 --output output/demo

# 合并巴西和葡萄牙目录
python3 findmyiptv.py --country BR --country PT

# 跨地区找西班牙语频道
python3 findmyiptv.py --language spa

# 只选央视和卫视
python3 findmyiptv.py --group 央视 --group 卫视

# 台名包含「新闻」或「BBC」
python3 findmyiptv.py --match 新闻 --match BBC --output output/news
```

国家和地区用两位字母，语言用三位字母，可查 [iptv-org 目录](https://github.com/iptv-org/iptv/blob/master/PLAYLISTS.md)。重复或混用 `--country` 和 `--language` 会合并目录。例如 `--country MX --language spa` 也会检测墨西哥以外的西语频道。全球模式根据频道 ID 区分各地同名频道，无需预先登记台名。

原版精选分组见 [channels.json](channels.json)。用 `--curated` 检测全部精选，或用 `--group` 指定分组。精选模式默认不限制总线路数，不能与国家或语言参数混用。重复使用同类筛选条件可匹配任一项，分组与台名同时指定时需同时满足。用 `--help` 查看完整参数。

## 筛选方式

默认从 [iptv-org/iptv](https://github.com/iptv-org/iptv) 读取全球或指定地区、语言的目录。精选模式额外使用 [best-fan/iptv-sources](https://github.com/best-fan/iptv-sources)，可用 `--basic` 跳过补充目录。跳过不可用目录，按地址去重，每台默认最多试 3 条线路。工具两次读取直播清单，检查分片序号是否前进，再把样本通过标准输入交给 FFmpeg 解码。每条通过的线路需要有声音和至少 12 帧画面。

同名频道优先选下载速度能跟上播放的线路，再比较实测分辨率和速度。短时抽测无法保证长期稳定，电视的网络和解码能力也会影响播放。工具只处理兼容的公网 HTTP(S) HLS，不支持加密、字节范围或需要登录的节目。

## 常见问题

- **找不到命令**　用 `python3 --version`、`curl --version`、`ffmpeg -version` 检查依赖。Windows 使用 `py -3 --version` 和 `curl.exe --version`。Mac 双击失败时可直接运行终端命令。
- **没有频道通过**　查看终端中的目录错误和失败统计。去掉关键词、提高线路上限或稍后重试。零结果会保留上次成功文件。
- **想找回上一版**　再次成功导出后，前一份 M3U 在同目录的 `previous.m3u`。最近成功的分组、画质、速度与淘汰统计见 `last-run.json`。
- **电脑能看，电视不能看**　检查播放器是否支持本地文件和相应编码，确认设备网络后重新实测并导入。

检测会直连第三方目录和媒体服务，对方可见请求来源 IP。仅访问你有权使用的内容。不要公开播放列表或实测报告。第三方目录和节目各有其使用条件。

## 许可证

版权所有 © 2026 FindMyIPTV contributors。社区版采用 [GNU 通用公共许可证第 3 版](LICENSE)（仅限第 3 版，`GPL-3.0-only`）发布，不提供担保。

开发测试使用离线合成数据，运行 `python3 -m unittest discover -s tests -v`。
