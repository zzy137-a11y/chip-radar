# 芯职雷达 Cloud 2.0 · 深圳数字 IC 实习

**这是可部署的云端网站源码，不是已上线的服务。** 初始看板沿用 V1 的 4 条历史/待核实记录；没有新增的实时采集结果。无需在个人电脑上安装定时器，也不使用 ChatGPT 定时任务。

## 1. 上线：GitHub Pages + GitHub Actions

默认方案为公开的个人求职信息网站。GitHub Free 公共仓库支持 Pages 与标准托管 Actions；网站、代码、公开岗位历史均可被其他人看到。不要提交简历、个人资料、密钥或未经授权转载的内容。收藏与投递进度仅保存在访问者当前浏览器，不上传。若要求访问控制，请改用带身份验证的托管服务，不要假设私有 GitHub 仓库就意味着 Pages 页面私有。

1. 登录 GitHub（https://github.com/new），建立名为 `chip-radar` 的 Public 空仓库；不要勾选自动生成 README。默认分支必须是 `main`。
2. 安装 Git（https://git-scm.com/downloads），解压本 ZIP，进入 `chip-radar-cloud` 目录，打开终端。依次执行：

   ```bash
   git init -b main
   git add .
   git commit -m "Initial Chip Radar Cloud"
   git remote add origin https://github.com/你的GitHub用户名/chip-radar.git
   git push -u origin main
   ```

   将示例中的用户名换成自己的；如 Git 首次使用要求配置身份，按其提示设置 `user.name` 和 `user.email`。按 GitHub 官方身份验证流程登录，勿将密码、Token 或 API key 发给他人。也可用 GitHub Desktop 发布本地仓库，但务必保留隐藏的 `.github/workflows/cloud.yml` 文件。
3. 在仓库 `Settings → Pages → Build and deployment → Source` 选择 `GitHub Actions`。若初次 push 已触发工作流且因未启用 Pages 失败，先完成此配置，再手动重跑。
4. 打开仓库 `Actions → 芯职雷达 · 云端更新与发布 → Run workflow → main`。确认 build、deploy 均为绿色。发布网址以部署步骤的输出及 Settings → Pages 显示为准，通常为 `https://你的GitHub用户名.github.io/chip-radar/`。
5. 默认工作流拥有保存 `state.json` 的 `contents: write` 权限。如果组织策略或分支保护禁止机器人推送，需管理员检查仓库 Actions 权限及分支规则；不要关闭不必要的保护。首次运行可以先不设置搜索 API。之后在 Actions 中检查每日执行情况。

官方说明：
- https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages
- https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule

## 2. 每日更新原理

`.github/workflows/cloud.yml` 的 `cron: '0 4 * * *'` 对应 UTC 04:00，即北京时间每天 12:00 触发。GitHub 云端拉取公开招聘信息，更新 `state.json` 并提交至 main，生成静态站点 `site/`，同一工作流通过 Pages 部署动作发布（不依赖机器人提交再触发 push 工作流）。手机、电脑通过固定网址查看；个人电脑关机不影响云端运行。GitHub Actions 可能延迟或跳过高负载时段的定时任务；公开仓库连续 60 天无活动时可能禁用定时。手动 `Run workflow` 可补跑。12 点是计划启动时间，不是完成时间；如必须严格 SLA，需另外使用有保障的云调度及告警。

## 3. 数据范围与准确性

`config.json` 默认配置 23 个公开入口（包括 2 个锦鲤求职入口及此前找到的企业招聘/检索链接），13 个全网检索词；入口是候选监测目标，不代表岗位在招，也不代表已经能解析。程序直接读取公开 HTML / JSON-LD，尝试识别明确岗位地点、实习性质、发布日期和截止日期。只接收含深圳的岗位；多城市含深圳也保留，仍需确认深圳实际名额。拒绝明显的固件、SDK、软件、模拟、芯片测试等非目标岗位。核心设计与相关方向可切换。

- 未知发布日期排在底部，不用收录时间、刷新时间或搜索引擎索引时间代替。
- 保存历史、合并重复记录，已识别的关闭信号或过期截止日期才标记已结束。无法访问不等于关闭，也不等于没有匹配岗位。默认显示未明确结束，而非已确认在招。
- 官网详情链接与平台链接尽量保留，官网明确的发布日期优先；普通招聘入口不冒充实习岗位详情。
- 监测区列出采集结果、候选详情和无法读取原因。每轮最多读取 60 个详情；长时间采集可能超时。当前采集器为轻量 HTML 解析器，Moka、飞书、北森、BOSS 等动态/登录页面可能无法解析。尊重 robots.txt 和访问限制，不绕过验证码或登录；网络重定向可能导致读取失败。新增专用适配器需针对各来源测试并确认自动访问许可。
- `BRAVE_API_KEY` 可选。到 https://api-dashboard.search.brave.com/ 注册并核查价格和条款，在仓库 `Settings → Secrets and variables → Actions → New repository secret` 创建同名 Secret，不能写进公开文件。未配置时只扫描公开配置入口；配置后另查询 BOSS、牛客、实习僧、企业招聘系统等公开索引，每轮最多 13 次搜索 API 请求，只使用结果发现链接，再从公开原页解析岗位；API 可能收费，需遵守数据使用及存储许可。搜索 API 也无法保证发现全部岗位。

## 4. 网站功能

发布日排序、7/30 天筛选、未公开日期筛选、关键词、RTL/SoC/CPU/IP/AI/ASIC 快捷筛选、核心设计/相关方向、招聘状态、有无官网详情、收藏、投递跟进、CSV 导出、来源采集报告。浏览器按北京时间计算最近发布时段，并根据截止日期展示状态；页面适配手机窄屏。收藏和跟进状态只在当前浏览器中保存，暂无账户系统/跨设备同步/自动投递。更新由管理员在 Actions 中操作，访问者不能随意触发后台采集。

## 5. 本地预览和验证

Python 3.10+，仅标准库。

```bash
python -m unittest -v
python cloud.py              # 仅构建初始/已有数据的静态网页
python cloud.py --update     # 尝试联网采集，生成 state.json、site/index.html
python -m http.server 8000 --directory site
```

打开 `http://localhost:8000`。`site/index.html` 也可单独作为静态预览打开。源代码 `tracker.py` 保留原版部分本地命令以兼容，云端不调用它们。

已完成 11 项离线 Python 测试（含模拟更新、持久化、失败保留历史、官网日期优先）及 JavaScript 语法检查。环境中的浏览器导航被管理策略拦截，未完成真实浏览器交互/视觉验证；未在真实 GitHub 仓库运行 workflow，未完成各企业实际联网采集或 Pages 发布测试。首次上线务必验证 Actions、Pages 与每个来源的状态。GitHub Pages 在中国大陆的访问质量可能因网络而异，尚未测试。

## 6. 后续升级方向（尚未实现）

增加针对重点公司招聘系统的合规适配器、逐源回归测试、发布日期证据和岗位 ID、来源健康趋势与故障告警；视使用量将 JSON 数据迁移到数据库、增加登录及跨设备私人投递跟进、可选自定义域名。当前选择静态前端与云端批处理是为了降低个人网站的运维成本。
