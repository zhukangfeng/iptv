# 亚洲电视订阅

[打开频道目录](https://zhukangfeng.github.io/iptv/) · [完整列表](https://zhukangfeng.github.io/iptv/all.m3u) · [通过清单检测](https://zhukangfeng.github.io/iptv/checked.m3u) · [XMLTV](https://zhukangfeng.github.io/iptv/epg.xml)

在播放器中添加远程播放列表，粘贴下列地址，开启每天刷新。节目单可单独添加。

```text
https://zhukangfeng.github.io/iptv/all.m3u
https://zhukangfeng.github.io/iptv/epg.xml
```

替换文件名可单独订阅地区，所有播放列表也提供同名 TXT 格式。

|文件|范围|
|---|---|
|checked.m3u|本次能读取 HLS 清单的频道|
|cn.m3u|中国大陆|
|tw.m3u|台湾|
|jp.m3u|日本|
|sg.m3u|新加坡|
|hk.m3u|香港|
|my.m3u|马来西亚|
|kr.m3u|韩国|
|cctv.m3u|CCTV+ 资讯与 CGTN，不含央视全套频道|
|weishi.m3u|部分卫视|

## 数据与限制

从 [iptv-org](https://github.com/iptv-org/iptv) 的地区索引中匹配 channels.json 列出的频道 ID 和 HTTPS 域名，另收录 CGTN 英语直播。仅提供链接，播放器直连第三方源站。频道归属各权利人，公开链接不代表在所有地区均获授权。请遵守源站条款，仅观看有权访问的内容。反馈链接失效或申请移除请提交 Issue。

检测只读取清单开头，不验证音视频分片、清晰度或长期稳定性。来源可能限制地区、设备及播放时段。完整列表保留检测失败的候选。节目单由 [EPG.pw](https://epg.pw/) 提供，按地区和频道名精确匹配，仅覆盖部分频道。

## 维护

GitHub Actions 每天 UTC 20:17（北京时间次日 04:17）运行，也可在 Actions → Daily IPTV → Run workflow 手动执行。任务可能排队。地区列表为空、总数较上次下降超过 35%、无可读清单或节目单完全缺失时停止部署，Pages 保留原版本。history.json 记录最近 30 次生成统计。

本地使用 Python 3.11 或更新版本，在虚拟环境中执行以下命令。浏览器访问 http://localhost:8000/ 查看页面。二维码和节目单指向线上地址。

```sh
python3 -m pip install -r requirements.txt
python3 build.py
python3 -m http.server 8000 --directory public --bind 127.0.0.1
```
