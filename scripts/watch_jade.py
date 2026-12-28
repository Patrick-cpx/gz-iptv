#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""翡翠台上游监控。

做三件事：
1. 从几个公开上游 M3U 里抽出港澳台频道的（名字, 地址）对；
2. 用 ffmpeg 真解码 5 秒做闸门（只看 ffprobe 握手成功会误判，见 README）；
3. 把这次能出画面的条目写成 jade_extra.m3u，并在 监测/翡翠台监测日志.md 追加一行记录。

主清单 gz.m3u 不在这里生成，也不在这里改：内地运营商单播地址只在广州联通线路上
有验证意义，必须由维护者实测后手动更新。
"""

import datetime
import json
import os
import re
import subprocess
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, ".state", "jade_seen.json")
OUT_M3U = os.path.join(ROOT, "jade_extra.m3u")
LOG = os.path.join(ROOT, "监测", "翡翠台监测日志.md")

UPSTREAMS = [
    ("xiweiwong/hk-iptv-auto · gz_ltlive.m3u",
     "https://cdn.jsdelivr.net/gh/xiweiwong/hk-iptv-auto@main/gz_ltlive.m3u"),
    ("xiweiwong/hk-iptv-auto · hk_live.m3u",
     "https://cdn.jsdelivr.net/gh/xiweiwong/hk-iptv-auto@main/hk_live.m3u"),
    ("fafa002/yf2025 · yiyifafa.txt",
     "https://cdn.jsdelivr.net/gh/fafa002/yf2025@main/yiyifafa.txt"),
    ("iptv.445569.xyz · live.m3u",
     "https://iptv.445569.xyz/live.m3u"),
    ("akiralereal/iptv · from-the-web.m3u",
     "https://cdn.jsdelivr.net/gh/akiralereal/iptv@main/from-the-web/from-the-web.m3u"),
]

KEY = re.compile(r"翡翠|明珠|TVB|無綫|无线|HOY|Viu|港台|有線|有线|澳門|澳门|鳳凰|凤凰")
URL = re.compile(r"^https?://\S+$")
EXTINF = re.compile(r"^#EXTINF")
MAX_TEST = 60
TEST_SECONDS = 5
GROUP = "港澳台·香港"


def fetch(url, timeout=40):
    req = urllib.request.Request(url, headers={"User-Agent": "iptv-jade-watcher/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def parse(text):
    """同时吃标准 M3U 和「名字,地址」两种写法。"""
    out = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if URL.match(line) and i > 0 and EXTINF.match(lines[i - 1].strip()):
            name = lines[i - 1].split(",")[-1].strip()
            out.append((name, line))
        elif "," in line:
            head, _, tail = line.rpartition(",")
            if URL.match(tail.strip()):
                out.append((head.strip(), tail.strip()))
    return out


def test(url):
    """空 stderr 才算可播：握上手但不出帧的流在这里会被判死。"""
    cmd = [
        "ffmpeg", "-hide_banner", "-v", "error",
        "-timeout", "8000000", "-rw_timeout", "8000000",
        "-i", url, "-t", str(TEST_SECONDS), "-an", "-f", "null", "-",
    ]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    except subprocess.TimeoutExpired:
        return False, "超时"
    err = (p.stderr or "").strip().replace("\n", " ")
    if p.returncode == 0 and not err:
        return True, ""
    return False, err[:100]


def main():
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    seen = {}
    if os.path.exists(STATE):
        with open(STATE, encoding="utf-8") as f:
            seen = json.load(f)

    cands, sources_hit = [], []
    for label, url in UPSTREAMS:
        try:
            pairs = parse(fetch(url))
        except Exception as e:
            print(f"[warn] {label}: {e}", file=sys.stderr)
            continue
        n = 0
        for name, u in pairs:
            if not KEY.search(name):
                continue
            if u in {c[1] for c in cands}:
                continue
            cands.append((name, u))
            n += 1
        sources_hit.append(f"{label}({n})")

    new_urls = [c for c in cands if c[1] not in seen]
    to_test = new_urls[:MAX_TEST]
    budget = MAX_TEST - len(to_test)
    if budget > 0:
        for name, u in cands:
            if budget <= 0:
                break
            rec = seen.get(u)
            if rec and rec.get("ok") and u not in {c[1] for c in to_test}:
                to_test.append((name, u))
                budget -= 1

    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    ok_items = []
    for name, u in to_test:
        good, why = test(u)
        rec = seen.setdefault(u, {})
        rec.setdefault("first_seen", now)
        rec["last_check"] = now
        rec["ok"] = good
        rec["name"] = name
        if good:
            ok_items.append((name, u))
        else:
            rec["last_error"] = why

    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(seen, f, ensure_ascii=False, indent=1, sort_keys=True)

    dedup, used = [], set()
    for name, u in ok_items:
        key = name.replace(" ", "").lower()
        if key in used:
            continue
        used.add(key)
        dedup.append((name, u))
    with open(OUT_M3U, "w", encoding="utf-8", newline="\n") as f:
        f.write("#EXTM3U\n")
        f.write("# 港澳台候选源 · 由 .github/workflows/watch-jade.yml 每 6 小时自动探测\n")
        f.write("# 判据：ffmpeg 解码 5 秒无错误输出才收录；仅代表 GitHub 机房可播，\n")
        f.write("# 香港本地版权限制的源在境内网络可能仍不可用，请在 APTV 里自行确认。\n")
        for name, u in dedup:
            f.write(f'#EXTINF:-1 group-title="{GROUP}",{name}\n{u}\n')

    with open(LOG, "a", encoding="utf-8", newline="\n") as f:
        f.write(
            f"- {now}：上游 {'、'.join(sources_hit)}；共 {len(cands)} 条相关候选，"
            f"本轮新地址 {len(new_urls)} 条，实测通过 {len(dedup)} 条。\n"
        )

    print(f"candidates={len(cands)} new={len(new_urls)} tested={len(to_test)} ok={len(dedup)}")


if __name__ == "__main__":
    main()
