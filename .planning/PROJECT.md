# 宜搭-金蝶中间件

## What This Is

宜搭（阿里低代码平台）与金蝶云星空旗舰版之间的数据同步中间件。实现采购订单等业务数据的双向实时同步，配备完整管理后台用于字段映射配置、同步监控和异常处理。面向使用宜搭做采购流程的企业用户，解决手动重复录入金蝶ERP的痛点。

## Core Value

宜搭提交采购订单后，数据自动、准确、实时地同步到金蝶系统，无需人工二次录入。

## Requirements

### Validated

<!-- Shipped and confirmed valuable. -->

(None yet — ship to validate)

### Active

<!-- Current scope. Building toward these. -->

- [ ] 宜搭采购订单数据实时同步到金蝶云星空（订单头 + 明细行）
- [ ] 金蝶单据状态变更实时回传宜搭（审核、关闭等）
- [ ] 金蝶后续业务数据同步回宜搭（付款、收货等）
- [ ] 可配置的字段映射（宜搭表单字段 ↔ 金蝶单据字段）
- [ ] 同步失败自动重试机制
- [ ] 同步异常通知相关人员
- [ ] 完整管理后台（同步日志查看、手动重试、映射配置）

### Out of Scope

<!-- Explicit boundaries. Includes reasoning to prevent re-adding. -->

- 双向冲突处理（同时修改同一笔订单） — 首版暂不考虑，后续迭代加入
- 大规模高并发（>500单/天） — 首版面向小规模场景，架构预留扩展能力
- 移动端管理界面 — 首版仅Web端管理后台
- 其他业务单据（销售订单、库存等） — 首版聚焦采购订单

## Context

- **金蝶版本**: 金蝶云星空旗舰版，通过WebAPI接口调用
- **宜搭**: 阿里云低代码平台，提供开放API和事件回调机制
- **现状**: 全新需求，之前宜搭和金蝶之间没有对接流程，数据完全靠人工
- **部署环境**: 云服务器（阿里云/腾讯云等）
- **数据量**: 小规模，每天<500单采购订单

## Constraints

- **Tech Stack**: Python（FastAPI/Flask） — 用户选择
- **金蝶接口**: 必须通过金蝶云星空WebAPI，受其限流和认证机制约束
- **宜搭接口**: 必须通过宜搭开放平台API，受其事件回调机制约束
- **实时性**: 用户期望实时同步，不能接受定时批量的延迟
- **数据完整性**: 采购订单包含订单头和明细行，需保证主从数据的一致性

## Key Decisions

<!-- Decisions that constrain future work. Add throughout project lifecycle. -->

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Python技术栈 | 生态丰富，金蝶API有现成SDK，用户熟悉 | — Pending |
| 可配置字段映射 | 不同客户的宜搭表单结构不同，需灵活适配 | — Pending |
| 自动重试+通知 | 网络波动和API限流不可避免，需自动恢复能力 | — Pending |
| 双向同步 | 用户需要金蝶状态变更回传宜搭，不仅是单向推送 | — Pending |
| 冲突处理暂不实现 | 增加复杂度，首版先跑通基本流程 | — Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-04-20 after initialization*
