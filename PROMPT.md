# Prompts for a local AI assistant

Copy a prompt into an assistant that can use your computer's terminal. Replace the locations, language or channel names with your own. [中文提示词](#中文提示词)

### Find local stations

> Use https://github.com/flyingbearmt/FindMyIPTV-Community on this computer. Check Python, curl and FFmpeg. Test up to 40 candidates from the Australian catalog using --country AU. Save both formats in output/au and tell me how to load the playlist in VLC. Keep the results on my computer.

### Watch in another language

> Use https://github.com/flyingbearmt/FindMyIPTV-Community to find French-language channels around the world. Run --language fra --limit 30 --output output/french on my home network. Report the station names and measured resolutions, without printing any stream URLs.

### Comparar canales de varios países

> Usa https://github.com/flyingbearmt/FindMyIPTV-Community en este equipo. Prueba hasta 40 señales de México y Argentina con --country MX --country AR --limit 40 --output output/latam. Verifica los archivos M3U y TXT y dime cómo actualizarlos. No publiques los resultados.

### Update a playlist

> Rerun my previous FindMyIPTV-Community command on this network with the same filters and output folder. Compare the old and new lists by channel ID. If the run fails, keep the previous files and explain the errors. Do not upload anything.

### Instructions for the assistant

Run the existing CLI on the viewer's network. If only a cloud terminal is available, give local commands instead. Use Python 3.10+, curl 8.4+ and FFmpeg. Look up [catalog codes](https://github.com/iptv-org/iptv/blob/master/PLAYLISTS.md) as needed. Country and language options take the union of their catalogs. Respect the requested limits. Check the exit code before reading results. On success, verify that the new report's selected count equals the M3U entry count and the TXT channel count, excluding group headers. Return absolute paths and a repeatable command. Keep stream URLs, playlists and reports local.

## 中文提示词

选一段发给能使用你电脑终端的助手。台名、分组和数量都可以改。只有在观看网络上执行，结果才代表那条网络。

### 第一次使用

> 请使用 https://github.com/flyingbearmt/FindMyIPTV-Community ，本机已有就直接用。读 PROMPT.md，检查依赖，在我的网络上从全球目录抽测 60 条线路并生成去重的 M3U 和 TXT。完成后列出分组数量、文件绝对路径和重新检测命令，教我如何用 VLC 打开。不要上传结果。

### 按地区或语言选台

> 请用 https://github.com/flyingbearmt/FindMyIPTV-Community 在这台电脑上实测日本和韩国的频道，使用 `--country JP --country KR --limit 40 --output output/asia`。保留原文台名，告诉我每个地区有多少频道可用。不要把地址或文件上传。

### 只看央视、卫视和港澳台

> 按 https://github.com/flyingbearmt/FindMyIPTV-Community 的 PROMPT.md 在本机检测。只选央视、卫视、港澳台三个分组，保存到 output/family。告诉我央视综合、北京卫视和湖南卫视有没有入选，没入选的请单独列出，不要补入未通过检测的地址。

### 按台名找新闻

> 请按 https://github.com/flyingbearmt/FindMyIPTV-Community 的 PROMPT.md 在本机筛选台名含「新闻」「BBC」或「CNN」的频道，输出到 output/news。按画质和实测下载倍速列出结果，不要在聊天里贴直播地址。

### 少用流量试跑

> 用 https://github.com/flyingbearmt/FindMyIPTV-Community 里的 PROMPT.md 在本机试跑，只检测最多 10 条候选线路，输出到 output/demo，不改动我原来的列表。没有频道通过也请停下，告诉我原因。不要自动扩大范围。

### 换了网络，更新列表

> 使用本机的 FindMyIPTV-Community，按 PROMPT.md 在当前网络重新运行 `python3 findmyiptv.py --group 央视 --group 卫视 --group 港澳台 --output output/family`。对比更新前后的频道名，说明新增和未再入选的频道。若检测失败，请保留旧文件，明确告诉我本次没有更新。

### 排查问题，不重新下载

> 在本机 FindMyIPTV-Community 项目中只检查依赖、上次命令的终端输出以及 output 目录已有的文件。不要联网重新检测。核对 M3U、TXT 和 last-run.json 的频道数及时间，说明能确认的失败原因与下一步建议。不要打印任何直播地址。

## 给执行助手的约定

1. 优先使用已有的 Community 目录。没有时可克隆 `https://github.com/flyingbearmt/FindMyIPTV-Community.git` 到新目录。只有云端环境时请给出可在用户电脑执行的命令，不要把云端结果当作用户网络实测。
2. 按用户要求执行。若只要求诊断，跳过扫描。检查 Python 3.10+、curl 8.4+、FFmpeg。完整扫描可能消耗数百 MB，`--limit` 限制候选线路数，不能保证字节预算。
3. 在仓库目录运行 `python3 findmyiptv.py scan`，Windows 可用 `py -3`。使用 `--country JP`、`--language spa` 选择地区或语言，可重复或合并。用 `--match` 筛选台名。只有用户要求原版精选时才使用 `--curated` 或 `--group` 并查看 `channels.json`。特殊需求用 `--output output/名称` 避免覆盖其他列表。无需改变路由器设置。
4. 等待命令结束。先检查退出码。成功后核对本次输出目录的 `last-run.json` 时间与 `selected`、M3U 的 `#EXTINF:` 行数和 TXT 除分组行外的频道数。失败时旧文件可能仍在，依据本次终端信息说明情况。不要把未匹配或未抽到的台断言为永久失效。
5. 给出本机文件绝对路径、分组数、未命中的指定台名和可复用的完整命令。请用户更新后重新导入文件。仅在本机处理报告和播放地址，不提交、不上传。
