# GAP-10 — AI原生执行隔离（169盘点）

- **acceptance_state:** open
- **verification_state:** partial（所列本机验证已执行，正式／外部验收开放）
- **本轮代码归属：** C169-04；保留Go信任与systemd硬门槛

## 依据与覆盖

本记录将[168对应只读审查](<../168-audit/GAP-10.md>)、[168批次交付及修复结论](<../168-batch-functional-closure.md>)和本轮负责人确认的代码／部署变化分开。既有路径为明确复用的源码证据，不宣称169再次逐分支审计、重跑历史用例或完成正式验收。

确认旧release broker unit使用active配置symlink，而Go trusted逐祖先拒绝symlink。修复由root helper只解释协调器受管指针并核对准确release／configuration／pending／current绑定，然后向Go传真实路径，不修改trusted拒绝规则。

## implementation_locations

- [nativeruntime](<../../../app/backend/internal/nativeruntime>)
- [native](<../../../app/deploy/native>)

### 169具体消费者／本轮重读位置

- [broker_service.py](<../../../app/deploy/release/broker_service.py>)
- [linux_host.go](<../../../app/backend/internal/nativeruntime/linux_host.go>)
- [linux_server.go](<../../../app/backend/internal/nativeruntime/linux_server.go>)
- [controller.py](<../../../app/deploy/release/controller.py>)
- [catalog.py](<../../../app/deploy/release/catalog.py>)

## 本轮处置与消费边界

- Docker、WSL、虚拟机、模拟器禁止；API能够运行不证明AI原生隔离安装成功。

## current_remaining

符合systemd>=255、cgroup-v2、可信root路径及精确Node／Codex／依赖pin的目标隔离、网络与资源限制仍待真实验收；当前systemd249主机不启用broker／agent worker。

## 本轮实际验证与仍未验证

便携发布夹具通过；4项原生Linux symlink明确skip，目标249不满足broker255，没有真实原生隔离运行。 统一数字及准确输入以[最终回执](<../../quality/evidence/batch-round-169/169-final-verification.json>)和[验证说明](<../../quality/169-batch-functional-verification.md>)为准。

原生Linux／真实cloud／model／TG／平台／正式Android仍未执行；目标仅工具安装，DB／CA／应用未初始化，部署受本机凭据ACL阻断，不绕过。浏览器daemon失败、无媒体；SSR不是交互证据。所有23正式包保持open，未把源码审查当业务测试。
