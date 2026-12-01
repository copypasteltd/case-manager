# GAP-08 — 工作台与通知（169盘点）

- **acceptance_state:** open
- **verification_state:** partial（所列本机验证已执行，正式／外部验收开放）
- **本轮代码归属：** C169-06目标部署的普通notification子集（待执行）

## 依据与覆盖

本记录将[168对应只读审查](<../168-audit/GAP-08.md>)、[168批次交付及修复结论](<../168-batch-functional-closure.md>)和本轮负责人确认的代码／部署变化分开。既有路径为明确复用的源码证据，不宣称169再次逐分支审计、重跑历史用例或完成正式验收。

现有工作台计数、原会话读取、站内通知、重试和个人TG同意／未知状态对账保留。Local-server拟启用普通站内notification，不给未配置TG通道制造投递成功。

## implementation_locations

- [notification](<../../../app/backend/internal/notification>)
- [task_participants.go](<../../../app/backend/internal/project/task_participants.go>)
- [workbench](<../../../app/backend/internal/workbench>)
- [task_inventory.go](<../../../app/backend/internal/workbench/task_inventory.go>)
- [0124_task_collaboration.sql](<../../../app/backend/migrations/0124_task_collaboration.sql>)
- [0127_agent_fixed_notifications.sql](<../../../app/backend/migrations/0127_agent_fixed_notifications.sql>)
- [fixed-delivery.tsx](<../../../app/mobile/src/pages/secretary/fixed-delivery.tsx>)
- [fixed-deliveries.ts](<../../../app/packages/contracts/src/fixed-deliveries.ts>)
- [ConversationFixedDelivery.tsx](<../../../app/web/src/ConversationFixedDelivery.tsx>)
- [fixed-delivery-navigation.ts](<../../../app/packages/contracts/src/fixed-delivery-navigation.ts>)
- [0132_telegram_grant_delivery.sql](<../../../app/backend/migrations/0132_telegram_grant_delivery.sql>)

## 本轮处置与消费边界

- 已读、排队、送达、业务处理完成继续独立；无Bot配置不启用TG sender。

## current_remaining

真实群／个人收件人、跨渠道投递／未知状态对账和完整工作台业务验收仍开放；本机站内worker是否启用及运行需实际回执。

## 本轮实际验证与仍未验证

本轮已按确认任务执行所列本机检查；本编号既有证据按原出处复用，没有重新签署全部业务／正式验收。 统一数字及准确输入以[最终回执](<../../quality/evidence/batch-round-169/169-final-verification.json>)和[验证说明](<../../quality/169-batch-functional-verification.md>)为准。

原生Linux／真实cloud／model／TG／平台／正式Android仍未执行；目标仅工具安装，DB／CA／应用未初始化，部署受本机凭据ACL阻断，不绕过。浏览器daemon失败、无媒体；SSR不是交互证据。所有23正式包保持open，未把源码审查当业务测试。
