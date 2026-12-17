# 芯职雷达 Cloud 5.0 · 深圳与上海数字 IC 实习

项目在原仓库 [zzy137-a11y/chip-radar](https://github.com/zzy137-a11y/chip-radar) 持续开发。查看 [Actions](https://github.com/zzy137-a11y/chip-radar/actions) 的 deploy 结果确认发布状态。初始 4 条记录仅用于历史跟踪。页面可读取、出现投递按钮或截止日未到，都不能确认当地仍有名额。

## Cloud 5.0 · 2026-12-17

[查看官网审计快照](https://zzy137-a11y.github.io/chip-radar/audit.html)。使用隔离浏览器逐项检查 52 个入口和 8 个专项页，按职位行或详情链接去重。审计包含人工核对，仅代表当次观察。每日采集仍独立运行，并有翻页和详情数量上限。

- 北森读取滚动追加的列表，排除热招推荐。Moka 识别数字分页、独立项目与城市条件。中兴微电子和大普微改为直达职位列表。
- 飞书和字节按同一搜索条件翻页，排除重复链接。补录字节芯片物理、小米 CPU 研发辅助实习，均为上海相关方向，暂未确认名额。
- Workday 增加同一招聘站点的分片站点地图发现。华为尝试从官网公开列表响应提取实习类型、城市和职位编号。访问规则重定向或返回 429 时停止，两者本次仅通过离线测试。
- 参考 career-agent、Hiring-Radar、job-radar 的来源分层、分页停止与企业适配思路，在本项目中独立实现。

## 1. 部署与维护

在已有 main 上提交更新，保留历史。公开仓库只保存公开数据，密钥、简历和个人投递记录请勿提交。

1. 在仓库 `Settings → Pages → Build and deployment → Source` 选择 `GitHub Actions`。若初次 push 已触发工作流且因未启用 Pages 失败，先完成此配置，再手动重跑。
2. 打开仓库 `Actions → 芯职雷达 · 云端更新与发布 → Run workflow → main`。确认 build、deploy 均为绿色。发布网址以部署步骤的输出及 Settings → Pages 显示为准，通常为 `https://zzy137-a11y.github.io/chip-radar/`。
3. 默认工作流拥有保存 `state.json` 的 `contents: write` 权限。如果组织策略或分支保护禁止机器人推送，需管理员检查仓库 Actions 权限及分支规则；不要关闭不必要的保护。首次运行可以先不设置搜索 API。之后在 Actions 中检查每日执行情况。

官方说明：
- https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages
- https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule

## 2. 每日更新原理

`.github/workflows/cloud.yml` 的 `cron: '0 4 * * *'` 对应 UTC 04:00，即北京时间每天 12:00 触发。GitHub 云端拉取公开招聘信息，更新 `state.json` 并提交至 main，生成静态站点 `site/`，同一工作流通过 Pages 部署动作发布（不依赖机器人提交再触发 push 工作流）。手机、电脑通过固定网址查看；个人电脑关机不影响云端运行。GitHub Actions 可能延迟或跳过高负载时段的定时任务；公开仓库连续 60 天无活动时可能禁用定时。手动 `Run workflow` 可补跑。12 点是计划启动时间，不是完成时间；如必须严格 SLA，需另外使用有保障的云调度及告警。

## 3. 数据范围与准确性

`config.json` 默认配置 61 个入口（包括 2 个锦鲤求职入口及此前找到的企业招聘/检索链接），40 个岗位检索词和 16 个可选全网检索词；入口是候选监测目标，不代表岗位在招，也不代表已经能解析。程序直接读取公开 HTML / JSON-LD，尝试识别明确岗位地点、实习性质、发布日期和截止日期。只接收含深圳的岗位；多城市含深圳也保留，仍需确认深圳实际名额。拒绝明显的固件、SDK、软件、模拟、芯片测试等非目标岗位。核心设计与相关方向可切换。

- 未知发布日期排在底部，不用收录时间、刷新时间或搜索引擎索引时间代替。
- 保存历史、合并重复记录，已识别的关闭信号或过期截止日期才标记已结束。无法访问不等于关闭，也不等于没有匹配岗位。默认显示未明确结束，而非已确认在招。
- 官网详情链接与平台链接尽量保留，官网明确的发布日期优先；普通招聘入口不冒充实习岗位详情。
- 监测区列出采集结果、候选详情和无法读取原因。每轮最多读取 60 个详情；长时间采集可能超时。当前采集器为轻量 HTML 解析器，Moka、飞书、北森、BOSS 等动态/登录页面可能无法解析。尊重 robots.txt 和访问限制，不绕过验证码或登录；网络重定向可能导致读取失败。新增专用适配器需针对各来源测试并确认自动访问许可。
- `BRAVE_API_KEY` 可选。到 https://api-dashboard.search.brave.com/ 注册并核查价格和条款，在仓库 `Settings → Secrets and variables → Actions → New repository secret` 创建同名 Secret，不能写进公开文件。未配置时只扫描公开配置入口；配置后另查询 BOSS、牛客、实习僧、企业招聘系统等公开索引，每轮最多 13 次搜索 API 请求，只使用结果发现链接，再从公开原页解析岗位；API 可能收费，需遵守数据使用及存储许可。搜索 API 也无法保证发现全部岗位。

## 4. 网站功能

发布日排序、7/30 天筛选、未公开日期筛选、关键词、RTL/SoC/CPU/IP/AI/ASIC 快捷筛选、深圳与上海地点筛选、历史记录开关、收藏、投递跟进、CSV 导出、来源采集报告。浏览器按北京时间计算最近发布时段，并根据截止日期展示状态；页面适配手机窄屏。收藏和跟进状态只在当前浏览器中保存，暂无账户系统/跨设备同步/自动投递。更新由管理员在 Actions 中操作，访问者不能随意触发后台采集。

## 5. 本地预览和验证

Python 3.10+，仅标准库。

```bash
python -m unittest -v
python cloud.py              # 仅构建初始/已有数据的静态网页
python cloud.py --update     # 尝试联网采集，生成 state.json、site/index.html
python -m http.server 8000 --directory site
```

打开 `http://localhost:8000`。`site/index.html` 也可单独作为静态预览打开。源代码 `tracker.py` 保留原版部分本地命令以兼容，云端不调用它们。

离线测试与基础网页构建仅需标准库。云端另安装 Playwright 并使用运行器的 Chrome，以无窗口模式读取字节跳动公开芯片职位列表首屏及实习详情。通过职位自身的城市、实习类型、职位 ID 复核，不使用整站时间戳。其他动态网站仍可能无法识别。Windows 如需本地复现该功能，可在独立虚拟环境中安装与 cloud.yml 相同版本的 playwright，设置 PowerShell 环境变量 `$env:RADAR_BROWSER='msedge'` 后运行联网更新。

第三方 datePosted 与官网发布日期按来源区分。只有“时间”或“刷新”的文本不作为发布日期。职位列表出现多个岗位时分别保留各自详情链接。若所有来源均未匹配，保留历史并显示本轮结果。Actions 构建通过仅表示代码执行完成，请同时核对来源报告和部署结果。

## 6. 更新说明与维护约定

每次功能发布须同步修订 config.json 中 release.version 与 release.summary，并在 CHANGELOG.md 追加改动。网站下方的“更新说明”展示当前版本及最近一次更新内容。每次运行还会在 Actions 摘要及数据提交中注明本轮任务和新增数。定时更新仅刷新数据。

公开检索使用通用岗位名称，不连接私人表格。除 BOSS 外，三个公开平台每天各查数字 IC 设计和一个轮换词，各自 40 天覆盖一次词库。搜索框支持任意关键词，空格分隔的词需同时匹配。点击城市外链才会在 BOSS 直聘搜索。动态页面仅在浏览器依赖可用时渲染，遇验证或登录限制停止该来源。BOSS 直聘、牛客、猎聘等不能保证每天读取成功。监测入口可展开查看原站与逐项结果。

## 7. 入口复测与公开详情

[原 41 个入口检查表](SOURCE_AUDIT.md) 记录各自实际可读程度。Cloud 2.2 补充 4 个企业官网与 2 个列表页。动态渲染按公开页面可见的职位字段筛选，不保存登录态，不处理验证码。部分站点只覆盖列表首屏。官网核实日期优先，平台日期注明出处，未公开日期排在末尾。

config.json 的 public_postings 可填写 BOSS 直聘、猎聘、牛客、实习僧不含追踪参数的公开职位详情链接，用于在搜索页不可用时单独复查已公开岗位。只提交可公开分享的链接。不要提交登录凭据、Cookie 或个人分享码。链接本身没有在招含义，无法公开读取则跳过。


## Cloud 3.0 本机补充任务

Windows 运行 ./install-boss.ps1 安装或更新。依赖 Git、Python 3.10+ 和 Edge。任务 ChipRadar-BOSS 在当前用户登录 3 分钟后运行，每个北京时间自然日成功后跳过。云端每天中午和手动触发仍执行完整采集，代码推送直接发布已核实的快照和本机补充数据。

打开 %LOCALAPPDATA%\ChipRadar 中的 BOSS.lnk 完成首次登录，然后关闭专用窗口。Retry.lnk 可手动重试。status.json 记录最近结果。IP 验证、限流或登录失效时停止，不会自动解题。可在任务计划程序中禁用或删除 ChipRadar-BOSS，若为启动目录回退模式则删除 shell:startup 下同名快捷方式。

BOSS 的带参数搜索仅供手动使用。本机检查无参数职位页发现的候选和已知无参数详情，也可在该目录 links.txt 每行提供一个可公开的完整详情网址。默认检查上限 10 条，不保证命中两个城市。只有审核过白名单字段的公司、职位、工作城市、日期、状态及无参数链接会写入公开仓库 boss.json。不会同步个人资料、聊天内容、登录配置、带参数网址或浏览器数据。同步使用本机 Git Credential Manager，仅快进推送。失败则保留 pending.json 下次重试。独立配置仍可能触发 IP 验证。

Workday 入口检查各企业公开站点地图，列表可能只覆盖部分岗位。已找到的职位使用官网 JobPosting 的 datePosted 字段，未知日期不做推算。


## Edge 助手 2.0.0

[安装与使用](edge-helper/使用说明.txt) · [下载 ZIP](https://zzy137-a11y.github.io/chip-radar/chip-radar-edge.zip)

仅用户点击后注入当前支持的职位页。手动合并仅把岗位字段传入当前看板页面内存，不上传服务器。独立的本机岗位库不连接开机任务。BOSS 为首要适配目标，其余三站试验支持。真实页面结构、登录和访问规则会影响效果。

在 Windows 上安装 Playwright 和 Edge 后运行 `python test_edge_helper.py --edge`。测试使用一次性浏览器配置和拦截的离线样例，仅临时测试副本添加四站和测试看板权限来代替工具栏点击。发布版不含长期网站权限。
