#!/bin/zsh
# SPDX-FileCopyrightText: 2026 FindMyIPTV contributors
# SPDX-License-Identifier: GPL-3.0-only
set -eu
cd "${0:A:h}"
export PATH="/opt/homebrew/opt/curl/bin:/usr/local/opt/curl/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
echo "FindMyIPTV Community"
echo "Country / 地区 (US, JP, BR...)   Language / 语言 (eng, spa, fra...)"
echo "Enter = World / 全球抽样    * = 中文与国际精选"
read -r "choice?Code / 代码: "
case "$choice" in
    '')  python3 findmyiptv.py scan ;;
    '*') python3 findmyiptv.py --curated ;;
    ??)  python3 findmyiptv.py --country "$choice" ;;
    ???) python3 findmyiptv.py --language "$choice" ;;
    *)   echo "Expected a 2 or 3 letter code / 请输入两位或三位字母代码"; exit 2 ;;
esac
open -R "$PWD/output/live.m3u"
