# GBP Monitor V3.0 · 汇英通

[English](#english) · [中文](#中文)

**[在线交互演示 / Live interactive demo](https://gbp-monitor-demo.streamlit.app/)** · 无需登录 / No login required · 模拟数据 / Synthetic data

![GBP Monitor desktop overview](assets/screenshots/desktop-market-overview.png)

> 截图使用空白本地数据卷和禁用采集的公开候选版生成，不包含真实报价、私人历史记录或数据源授权暗示。

## 中文

GBP Monitor 是一个在本地 Docker 环境运行的英镑/人民币汇率监测与决策支持原型。它将网页界面与定时采集拆分为两个服务，提供多来源比较、历史趋势、数据质量、成本估算和目标汇率提醒等七个工作台。

### 项目事实

- V3.0 支持本地 Docker 运行。独立的模拟数据演示版已部署至 Streamlit Community Cloud，支持公网访问；真实数据采集服务仍在本地运行。
- 用户曾确认完成 15 项本地验收；原始验收清单未包含在源码中，本仓库不把该结论表述为独立复测结果。
- 本项目在需求拆解、代码生成、调试和文档整理中使用了 AI 辅助。
- 本项目没有集成 LLM、RAG、向量数据库或自主 Agent；定时采集器是传统自动化任务，不是 LLM Agent。
- “14 家金融机构接入框架”表示代码覆盖或查询入口，不表示 14 家来源均已获授权、稳定可采集或可用于商业用途。

### 架构

```mermaid
flowchart LR
  U[本地浏览器] --> W[Streamlit Web]
  W --> S[(共享 SQLite / 快照)]
  C[定时采集器] --> Q[数据质量与标准化]
  Q --> S
  E[本地 .env\n不提交] --> W
  E --> C
  W --> P[七个工作台]
```

### 本地运行

前置条件：Docker Desktop 与 Docker Compose。

```bash
cp .env.example .env
```

为 `GBP_MONITOR_PASSWORD` 设置一个长密码。只有在你已确认自动访问权限时，才填写 `GBP_MONITOR_ALLOWED_SOURCES`；默认留空会安全停止联网采集。

```bash
docker compose up -d --build
docker compose ps
```

浏览器打开 `http://127.0.0.1:8518`。停止服务：

```bash
docker compose down
```

### 测试

```bash
python -m unittest -v test_regression_v30.py
python test_regression_v26.py --offline
docker compose config -q
```

发布候选副本的 V3 回归为 7/7 通过，V2.6 离线检查通过；本次整理环境未重新启动 Docker 或访问真实银行。详见 `docs/VERIFICATION.md`。

### 数据与合规

代码中包含公开网页的采集适配器，但仓库不附带银行网页内容、真实报价数据库、缓存、Cookie 或调试抓取。未发现书面数据授权证明，因此任何来源都默认禁用。使用者必须自行核实网站条款、robots 规则、频率限制、适用法律及再分发权限。本项目不提供金融建议，也不隶属于任何银行或金融机构。

### 许可

当前未授予本项目源码的开源再使用许可（保留所有权利）。依赖项有各自的许可，见 `THIRD_PARTY_NOTICES.md`。如果仓库未来公开，建议由项目所有者明确选择源码许可证后再添加 `LICENSE`。

## English

GBP Monitor is a local-Docker GBP/CNY exchange-rate monitoring and decision-support prototype. It separates the Streamlit interface from scheduled collection and provides seven workspaces for source comparison, history, data quality, cost estimation, and target-rate alerts.

### Verified project claims

- V3.0 supports local Docker operation. A separate synthetic-data portfolio demo is publicly hosted on Streamlit Community Cloud; live data collection remains local.
- The user previously confirmed 15 local acceptance checks. The itemised acceptance record was not present in the source, so this repository does not present that statement as an independently reproduced test result.
- AI tools assisted requirements breakdown, code generation, debugging, and documentation.
- No LLM, RAG, vector database, or autonomous agent is integrated. The scheduler is conventional automation, not an LLM agent.
- “14-institution integration framework” means code coverage or outbound query links; it does not mean all sources are authorised, reliable, or suitable for commercial use.

### Local setup

Install Docker Desktop and Docker Compose, then:

```bash
cp .env.example .env
docker compose up -d --build
```

Set a strong password first. Leave `GBP_MONITOR_ALLOWED_SOURCES` empty unless you have confirmed permission for automated access. Open `http://127.0.0.1:8518`.

### Scope and disclaimer

The public portfolio demo uses synthetic data exclusively. No live-user metrics, revenue, or bank endorsement is claimed. The repository contains no real database or captured bank pages. Users are responsible for source terms, robots rules, access frequency, applicable law, and data redistribution rights. This project is not financial advice.

![GBP Monitor mobile English view](assets/screenshots/mobile-english.png)

See `docs/ARCHITECTURE.md`, `docs/VERIFICATION.md`, `SECURITY.md`, and `THIRD_PARTY_NOTICES.md` for details.
