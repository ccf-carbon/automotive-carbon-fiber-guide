# CCF GitHub Blog

本项目是 CCF 面向全球批发商、经销商、改装店、汽车后市场品牌及 OEM/ODM 采购商的英文知识中心。内容以汽车碳纤维材料、制造、检验、适配和采购决策为主。`https://ccfrp.com/` 承接相关产品、服务和询价。文章在读者需要验证事实或采取下一步行动时链接到具体页面。

## 项目与部署

- 项目使用 Hugo 与仓库内的 PaperMod，生产工作流为 `.github/workflows/hugo.yaml`，版本为 Hugo Extended `0.168.0`。GitHub 仓库为 `ccf-carbon/automotive-carbon-fiber-guide`，默认分支为 `main`。
- 审计以仓库配置、Pages 工作流返回的 base URL 和线上 HTTP 响应为三份独立证据。对 URL、Canonical、重定向、Sitemap 或索引策略的修改须获得对应迁移或发布授权。
- 发布前检查源文件和 staged diff。用 `python scripts/check_public_safety.py` 检查索引与 Hugo 输入，用 `python scripts/check_public_safety.py --artifact <build-directory>` 检查干净构建目录。CI 的检查通过后才可上传 Pages artifact。

## 公开仓库资料保护

- 内部审计、清单、CSV、截图和工作文件保存在忽略的根目录 `site-analysis/`。未批准公开的草稿和计划放在 `docs/private-drafts/`。发布预览使用 `site-analysis/release-checks/`。Hugo 的 `draft` 只控制渲染，存入公开 Git 的内容应视为公开。
- `static/` 会复制到输出。`content/`、`assets/`、`data/`、`layouts/` 和 `themes/` 会直接或间接产生公开文件。仅放可公开素材，勿存放私有配置、客户或订单数据、凭据、环境文件、内部文档或 Git 元数据。新增 mount 时复核源检查和构建上传范围。
- 提交前检查 `git diff --cached --name-only`、`git diff --cached` 和安全检查结果。禁用强制添加内部资料。凭据放在受控的 GitHub Secrets 或本机保密设施。发现疑似有效凭据时只记录文件与凭据类型，通知所有者撤销或轮换，历史清理需单独批准。
- Goldmark 允许原始 HTML。审核原始 HTML、短代码、SVG 和嵌入脚本，提交与发布均使用经过审查的来源。

## 战略文章保护

- 保护有具体供应商、品牌或制造商推荐、排名、比较和采购榜单的已发布文章、草稿及后续新增稿件。通用的匿名供应商评估方法、车型适配和材料比较属于专业内容。
- 首期保护 `best-automotive-carbon-fiber-parts-suppliers-china-2026`、`custom-carbon-fiber-car-parts-manufacturers-worldwide`、`top-10-automotive-carbon-fiber-parts-manufacturers-2026`。逐篇取得明确授权后方可修改标题、正文、排名、图片、链接、CTA、Schema、URL、Canonical 或发布状态。
- 共享模板、样式、数据及推荐逻辑变更前后核对源码和生成 HTML。首期 SHA-256 基线位于本地 `site-analysis/phase-1/strategic-post-baseline.json`。草稿记录源文件和公开构建状态。

## 品牌事实和编辑证据

- CCF 为 Guangzhou Chui Chui Feng Automotive Products Co., Ltd. 的 B2B 品牌。广州为总部，清远为生产基地。企业事实以 `ccfrp.com` 及经确认的企业资料为准。车型品牌是车型应用标识。品牌中英文名、法人、站点及发布者署名应一致。
- 可描述公开披露的预浸料铺层、热压罐固化、后处理和人工终检。逐 SKU 的材料、制造路线、适配、结构性能、认证范围、CNC 工序及商务条件须引用相应证据。使用可公开且经授权的图片、工艺记录和检测信息。
- 技术文章应提供清晰定义、适用条件和可执行的验证方法。引用所用技术资料，加注具体对象和日期。不得虚构作者、评审、实测数据或更新时间。
