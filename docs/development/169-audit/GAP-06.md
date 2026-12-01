# GAP-06 — 账号生命周期（169盘点）

- **acceptance_state:** open
- **verification_state:** partial（所列本机验证已执行，正式／外部验收开放）
- **本轮代码归属：** 没有新增独立必修代码项；保留168修复

## 依据与覆盖

本记录将[168对应只读审查](<../168-audit/GAP-06.md>)、[168批次交付及修复结论](<../168-batch-functional-closure.md>)和本轮负责人确认的代码／部署变化分开。既有路径为明确复用的源码证据，不宣称169再次逐分支审计、重跑历史用例或完成正式验收。

同一成员邀请重发、旧邀请不可复活、重发后停用和角色操作原会话／MFA检查沿既有实现。此次保留168审查与修复证据，不重复提出已修问题。

## implementation_locations

- [identity](<../../../app/backend/internal/identity>)
- [authz](<../../../app/backend/internal/authz>)
- [invitation_reissues.go](<../../../app/backend/internal/identity/invitation_reissues.go>)
- [members.tsx](<../../../app/mobile/src/pages/settings/members.tsx>)

## 本轮处置与消费边界

- 不因部署便利建立默认共享密码、跳过MFA或扩大普通应用角色。

## current_remaining

公司开户／邀请可信交付、角色授予、MFA恢复及离职制度和实际管理员验收开放；新Local-server账户／凭据必须私有交付，不进入公开文档。

## 本轮实际验证与仍未验证

本轮已按确认任务执行所列本机检查；本编号既有证据按原出处复用，没有重新签署全部业务／正式验收。 统一数字及准确输入以[最终回执](<../../quality/evidence/batch-round-169/169-final-verification.json>)和[验证说明](<../../quality/169-batch-functional-verification.md>)为准。

原生Linux／真实cloud／model／TG／平台／正式Android仍未执行；目标仅工具安装，DB／CA／应用未初始化，部署受本机凭据ACL阻断，不绕过。浏览器daemon失败、无媒体；SSR不是交互证据。所有23正式包保持open，未把源码审查当业务测试。
