# Codex 接手说明 · 芯职雷达 Cloud 2.0

## 当前任务
在本地 Windows 开发环境接手现有源码，完成运行、测试、修复，再部署到已创建的 GitHub 仓库 `https://github.com/zzy137-a11y/chip-radar`。最终目标是独立云端网站，不使用 ChatGPT 定时任务，也不依赖本地电脑持续开机。

## 已知状态
- 现有 V2.0 源码在本目录；此前 GitHub 仓库已创建为 Public，默认 main，已提交 README.md；不要假定其余源码已经上传。开始时检查远端现状。
- 本地环境之前通过 11 项离线测试，真实招聘来源、浏览器交互、GitHub Actions、Pages 尚未验证；初始四条记录为历史或待核实，不代表当前在招。
- README 的空仓库初始化命令不再适用。优先在独立目录 clone 现有仓库，确认其状态后复制本目录的源文件（包括隐藏的 .github/），保留现有 .git 和其他用户改动；不要 force push 或重写历史。

## 执行顺序
1. 检查 Python 3.10+、Git 和本地项目目录；阅读 README、src/tracker.py、cloud.py、config/config.json、测试与 workflow；注意不要将 API 密钥、简历或个人信息放进公开仓库。
2. 运行 `python -m unittest -v` 和 `python cloud.py`，然后运行 `python -m http.server 8000 --directory site`，通过 `http://localhost:8000` 验证 PC/手机尺寸、发布日期排序、筛选、收藏、投递进度、CSV 导出。若端口占用改用其他端口。测试数据不当作真实数据。
3. 在用户允许的网络条件下运行 `python cloud.py --update`，逐源核实能否解析招聘详情。遵守网站访问规则，不绕过登录、验证码或限流。未知发布日期排在末尾；不能读取不代表已下架；区分历史、待核实和明确结束。不要编造招聘岗位、日期或来源。
4. 核实搜索范围仅深圳数字 IC 前端、RTL、SoC、CPU、IP、ASIC、GPU/NPU/AI 芯片等实习；FPGA、数字验证、中后端仅为备选。优先企业官网及公开招聘平台，排除明显无关岗位。按发布日期从新到旧，记录数据源健康与最后更新状态。
5. 在 clone 的仓库中同步经检查的项目文件，检查 git diff，保留 .github/workflows/cloud.yml。使用用户已授权的 GitHub 登录方式提交与推送；如需要授权、修改公开范围或付费 API，先告知用户，不索取密码或 Token。确认 GitHub Pages Source 为 GitHub Actions（若当前工具无权配置，让用户在 Settings → Pages 选择）。
6. 检查并手动触发 workflow，验证 build/deploy、数据持久化和实际 URL。计划为 UTC 04:00（北京时间每天 12:00），GitHub Actions 可能延迟，不能保证准点完成。预计网址 https://zzy137-a11y.github.io/chip-radar/ ，以真实部署输出为准；未通过不要声称上线。无 BRAVE_API_KEY 时不使用付费 API。
7. 汇报实际修改、测试结果、能解析的来源、失败来源、当前招聘数据质量、部署结果及剩余问题。若需要长期在中国大陆访问，单独验证网络可达性。后续再完善官网专用适配器、日期证据、监测告警等功能。

## 验收标准
本地页面可打开且功能通过验证；仓库完整源码与工作流可审查；真实云端构建/发布成功后才宣布上线。不能完成的事项列明原因和下一步操作。
