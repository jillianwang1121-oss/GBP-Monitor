
# Changelog

## V3.0.0 Public-release preparation — 2026-12-03

- Replaced the legacy third-party navigation component with native Streamlit controls.
- Removed the dependency whose package metadata did not declare a licence.
- Retained fail-closed data-source configuration and the no-public-deployment disclaimer.

## V3.0.0 GitHub release candidate — 2026-12-02

- Prepared an independent, local-Docker-only release candidate.
- Added bilingual documentation, architecture, verification, security, dependency notices, and release checklist.
- Removed secrets, databases, caches, captured pages/screenshots, virtual environments, backup data, certificate material, and cloud/HTTPS deployment configuration.
- Left every live data source disabled by default because no documentary authorisation was found.
- Disclosed AI-assisted development, the absence of LLM/Agent functionality, and the absence of public deployment.

## V3.0.0 - Original deployment build

- Web and scheduled collection run as separate Docker Compose services.
- Shared persistent SQLite (WAL), cache snapshot, background target checks and safe migrations.
- Fail-closed approved-source allow-list with a five-minute default interval.
- Password access gate, health checks and rotated logs.
- Backup/restore, local install/deploy scripts and V3.0 regression suite.
- Removed private database/cache, virtual environments, secrets and debug artifacts from delivery.
- Public deployment, real TLS/domain configuration and live bank authorization remain environment-specific and are not claimed as verified.

## V2.4.0 - Data Quality & Cost Optimization

### Added

- 数据质量检测引擎
- 汇率数值及异常价差检查
- 报价时效分类
- 传统银行持久化缓存
- 采集失败重试机制
- 缓存故障恢复
- 数据质量监控中心
- 严格及参考双模式比价
- Decimal高精度成本计算引擎
- 固定及比例手续费计算
- 收款方费用计算
- 有效汇率计算
- 多银行净到账方案比较
- Revolut独立持久化缓存
- 自动化回归测试脚本

### Changed

- 缓存报价不参与银行排行榜
- 过期报价不参与银行排行榜
- 新历史记录仅使用严格候选报价
- 汇率提醒仅使用严格候选报价
- 未知手续费不再默认按零计算
- 数字金融报价与传统银行独立展示

### Known Limitations

- 部分银行交易口径尚未完全核实
- 部分报价缺少完整发布时间
- 银行真实手续费暂不自动采集
- 反向购汇成本计算暂未实现
- Revolut依赖手动公开页面查询
- Monzo仅提供官方查询入口
- 尚未完成线上部署

## V2.3.0 - Digital Banking Expansion

- 新增浦发银行
- 新增Revolut参考报价
- 新增Monzo官方查询入口
- 金融机构覆盖范围扩展至14家

## V2.2.0 - Bank Coverage Expansion

- 新增中信银行
- 新增兴业银行

## V2.1.0 - Bank Coverage Expansion

- 新增工商银行
- 新增平安银行
- 新增汇丰银行

## V2.0.0 - Core Features

- 多银行汇率比较
- 历史汇率数据库
- 汇率趋势展示
- 目标汇率提醒

## V1.0.0 - MVP

- 初始汇率采集
- 基础换汇金额计算
- Streamlit产品原型

## 2.5.0 — 2026-12-01
- 接入全部七个工作台，复用 V2.4 数据采集及费用计算。
- 历史分析支持五种时间范围、多银行、统计与 CSV。
- 数据质量严格候选与比价规则统一；数字平台独立手动查询。
- 修正购汇提醒金额单位；新增离线回归、更新与启动脚本。
- 本地浏览器验收与真实银行联网测试仍需执行。

## 2.6.0
- Responsive CSS and native compact navigation; Chinese and simplified English workspaces.
- Validated URL preferences for language, page, amount, direction, mode and refresh.
- Preserved V2.5 core engines and Chinese workspaces. English presentation has reduced chart/detail parity; browser acceptance pending.
