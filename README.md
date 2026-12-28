# 广州联通 IPTV 直播源（APTV 订阅）

广州联通宽带、**没有 IPTV 机顶盒**的环境下，用 APTV / 任意 HLS 播放器直接观看的直播源清单。
全部地址都在广州联通线路上逐条实测过：**能出画面**才收录，不是“看起来能用”。

## 订阅地址

| 用途 | 地址 |
|---|---|
| 主清单（129 频道） | `https://cdn.jsdelivr.net/gh/Patrick-cpx/gz-iptv@main/gz.m3u` |
| 翡翠台候选（自动监控产出） | `https://cdn.jsdelivr.net/gh/Patrick-cpx/gz-iptv@main/jade_extra.m3u` |

在 APTV 里「添加订阅」填上面的地址即可。jsDelivr 有缓存，仓库更新后由工作流调用
`purge.jsdelivr.net` 主动刷新，通常几十秒内生效；若仍是旧内容，把地址里的 `@main` 换成
`@<commit 前七位>` 可以立刻拿到对应版本。

## 清单构成（129 个频道）

| 分组 | 数量 | 说明 |
|---|---|---|
| 央视 | 18 | CCTV-1 ~ CCTV-17 全部 1920×1080、16:9 |
| 卫视 | 34 | 含各省级卫视高清与 4K 版 |
| 港澳台·香港 | 20 | 翡翠台（含 2 条备用）、明珠台、TVB Plus、无线新闻、HOY 76/77/78、ViuTV、ViuTVsix、港台 31/32、有线新闻、凤凰三台等 |
| 港澳台·澳門 | 2 | 澳門 Macau、澳門資訊 |
| 港澳台·台湾 | 1 | TVBS 亚洲 |
| 广东本地 / 广东地方 | 14 | 广东卫视、体育、珠江、新闻、民生及佛山/中山等地市台 |
| 4K 超清 | 10 | 深圳卫视 4K 等 |
| IPTV 专区 / 付费频道 | 30 | IPTV 系列轮播频道与专业付费频道 |

EPG 使用 `http://epg.51zmt.top:8000/e.xml`，文件头已声明 `x-tvg-url`，播放器会自动抓取。

## 怎么测的

判活用的是**解码闸门**，不是握手探测：

```bash
ffmpeg -hide_banner -v error -timeout 8000000 -rw_timeout 8000000 \
       -i "$URL" -t 5 -an -f null -
```

标准错误输出**完全为空**才算可播。三条踩坑记录，也是这个仓库为什么不用自动化一把梭的原因：

1. `ffprobe -show_entries stream=codec_name,width,height` 会把“握手成功、但一个帧都不出”的流
   报成 `h264,1920,1080`，看起来完美，实际黑屏。
2. 并发开到 4 以上时，运营商的单播服务器和部分 CDN 会回**假 403**，把好源判死。串行或
   并发 2~3 才准。
3. 有些服务器（例如 `218.13.139.26`）在加入直播流的头一两秒必然报
   `non-existing PPS 0 referenced`，之后画面正常。这类只能用“多点取帧”复核：
   在第 5/15/25/40 秒各截一帧，都有画面才收。

频道身份也逐条核对过画面：确认翡翠台真的挂着 TVB 三色标和繁体中文字幕，而不是把
别的频道改名冒充。

## 来源与致谢

清单里没有一条是自己抓包得来的，全部建立在别人公开的工作之上：

| 来源 | 用了什么 |
|---|---|
| [HJM-ing/GDIPTV](https://github.com/HJM-ing/GDIPTV) | 广东联通 IPTV 的频道表与单播服务器地址（`120.87.19.109:80` 等），央视、卫视、广东本地、IPTV 专区、付费频道的主体框架来自这里，含其公开的共享 `accountinfo` 令牌 |
| [xiweiwong/hk-iptv-auto](https://github.com/xiweiwong/hk-iptv-auto) | 广州联通/电信/广电三份频道表与香港频道表；翡翠台的候选地址与上游聚合源线索由它引出。本仓库的 `scripts/watch_jade.py` 持续监控它的 `gz_ltlive.m3u`、`hk_live.m3u` |
| [hxu003/hk-iptv-auto](https://github.com/hxu003/hk-iptv-auto) | 其 `sources.txt` 指向的三个聚合源（下三行） |
| [fafa002/yf2025](https://github.com/fafa002/yf2025) | 聚合源；翡翠台 1080P 单播地址（`218.13.139.26:9901`）出自这里 |
| [iptv.445569.xyz](https://iptv.445569.xyz/live.m3u) | 聚合源；CCTV-16 等备用高清地址 |
| [akiralereal/iptv](https://github.com/akiralereal/iptv) | 聚合源 |
| 贵州广电 CDN（`shangyan-livod-cdn.cmsrict.com`） | CCTV-3/4/7/8/13/14/15/17 的 1080P 16:9 源，解决了这几个台在联通侧只有标清 4:3、APTV 无法全屏的问题 |
| tensila（`live2.tensila.com`） | 明珠台 |
| metvbox（`cdn.metvbox.stream`） | HOY 76、HOY 78、ViuTV、澳門 Macau、澳門資訊 |
| 香港有线、SiliconWeb、i-news、haititivi | 有线新闻台、HOY TV 官方直播、TVB 无线新闻台 |
| [51zmt](http://epg.51zmt.top:8000/e.xml) | EPG 节目单 |

各上游仓库的 README 与许可证请以原仓库为准；本仓库只做筛选、实测与编排，不对这些
地址的版权与可用性作任何承诺。

## 已知限制

- **`accountinfo` 令牌会过期。** 联通单播服务器的令牌是共享的，可能数天到数周失效，届时
  央视/卫视会集体 403。修复方式是回到 `HJM-ing/GDIPTV` 取新令牌后替换地址。
- **翡翠台主源是外省电信的单播服务器**（`218.13.139.26:9901`），在联通线路上能通，但属于
  临时性转发，随时可能关闭。清单里给了 3 条翡翠台地址互为备份，卡住就切下一条。
- **自动监控只能证明“GitHub 机房可播”。** Actions 跑在境外节点，测不了内地运营商单播，
  也过不了香港的本地版权限制。所以 `jade_extra.m3u` 是**候选池**，不等于在境内一定能看。
  主清单 `gz.m3u` 始终由维护者在广州联通线路上实测后手动更新。
- 港澳台频道多为第三方转播，画质与稳定性都不如央视/卫视，属正常现象。

## 更新机制

| 内容 | 谁在更新 | 频率 |
|---|---|---|
| `jade_extra.m3u`、`监测/翡翠台监测日志.md` | `.github/workflows/watch-jade.yml` | 每 6 小时 |
| `gz.m3u` 主清单 | 维护者在联通线路实测后提交 | 按需 |

`watch-jade.yml` 也可以手动触发（Actions 页面 → Run workflow）。

## 仓库结构

```
gz.m3u                     主清单，APTV 订阅用
jade_extra.m3u             翡翠台候选池，工作流自动生成
scripts/watch_jade.py      上游抓取 + ffmpeg 解码闸门 + 产出候选池
.github/workflows/         watch-jade（定时监控）、purge（清单更新后刷 CDN）
监测/翡翠台监测日志.md      每轮监控的时间、候选数、通过数
.state/jade_seen.json      已见过的地址与上次结论，避免重复计数
```
