# GAP-26 — 依赖安全与产物（169盘点）

- **acceptance_state:** open
- **verification_state:** partial（所列本机验证已执行，正式／外部验收开放）
- **本轮代码归属：** C169-03／04／05／06影响发布产物消费端

## 依据与覆盖

本记录将[168对应只读审查](<../168-audit/GAP-26.md>)、[168批次交付及修复结论](<../168-batch-functional-closure.md>)和本轮负责人确认的代码／部署变化分开。既有路径为明确复用的源码证据，不宣称169再次逐分支审计、重跑历史用例或完成正式验收。

第五发布工具、受控Skill候选输入、准确bundle／config／source摘要与安装版控制器均纳入整批源码和产物核验；最初Node20不满足仓库Node22.15至22.x构建基线；主线后续报告已独立原生安装Node22.23.4／Go1.27.3／PG18.6，不改系统默认工具，尚未启DB／应用或完成本轮构建。

## implementation_locations

- [package-lock.json](<../../../app/package-lock.json>)
- [release](<../../../app/deploy/release>)
- [verify_candidate_164.py](<../../../app/scripts/verify_candidate_164.py>)

### 169具体消费者／本轮重读位置

- [broker_service.py](<../../../app/deploy/release/broker_service.py>)
- [skill-release.ts](<../../../app/agent-runtime/src/skill-release.ts>)
- [build_native_runtime_release.py](<../../../app/scripts/build_native_runtime_release.py>)
- [skill_release_packaging_test.py](<../../../app/scripts/skill_release_packaging_test.py>)

## 本轮处置与消费边界

- 不得删减SDK／broker限制、静默重标draft或隐藏依赖公告以求部署通过。

## current_remaining

最终repair5服务器包构建及独立bundle检查通过（137迁移／806文件），引用文档hash改变后重新打包；Linux执行、正式签名／生产安全验收及Android新包未完成。

## 本轮实际验证与仍未验证

本轮已按确认任务执行所列本机检查；本编号既有证据按原出处复用，没有重新签署全部业务／正式验收。 统一数字及准确输入以[最终回执](<../../quality/evidence/batch-round-169/169-final-verification.json>)和[验证说明](<../../quality/169-batch-functional-verification.md>)为准。

原生Linux／真实cloud／model／TG／平台／正式Android仍未执行；目标仅工具安装，DB／CA／应用未初始化，部署受本机凭据ACL阻断，不绕过。浏览器daemon失败、无媒体；SSR不是交互证据。所有23正式包保持open，未把源码审查当业务测试。
