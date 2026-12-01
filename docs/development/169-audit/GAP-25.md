# GAP-25 — 生产数据持久化（169盘点）

- **acceptance_state:** open
- **verification_state:** partial（所列本机验证已执行，正式／外部验收开放）
- **本轮代码归属：** C169-06独立PG18准备／普通schema137升级（待执行）

## 依据与覆盖

本记录将[168对应只读审查](<../168-audit/GAP-25.md>)、[168批次交付及修复结论](<../168-batch-functional-closure.md>)和本轮负责人确认的代码／部署变化分开。既有路径为明确复用的源码证据，不宣称169再次逐分支审计、重跑历史用例或完成正式验收。

目标PG14与历史0035的UNIQUE NULLS NOT DISTINCT不兼容；主线选择独立PG18而非改写历史迁移或污染既有数据库。普通应用／迁移身份分离、TLS和持久目录必须真实核对。

## implementation_locations

- [migrations](<../../../app/backend/migrations>)
- [platform](<../../../app/backend/internal/platform>)

### 169具体消费者／本轮重读位置

- [controller.py](<../../../app/deploy/release/controller.py>)
- [0035_purchase_fulfillment.sql](<../../../app/backend/migrations/0035_purchase_fulfillment.sql>)
- [0137_project_template_files.sql](<../../../app/backend/migrations/0137_project_template_files.sql>)

- [local_server.py](<../../../app/deploy/bootstrap/local_server.py>)
- [test_local_server.py](<../../../app/deploy/bootstrap/test_local_server.py>)

## 本轮处置与消费边界

- 此为普通新目标部署／schema升级，不重引历史数据迁移、PITR或容灾门槛。

- 首装工具／17组夹具已写、未执行；指定copypaste_migrator与copypaste_app两个DB登录分离，四服务各独立OS身份，仅拿普通runtime DB凭据，不宣称逐服务DB登录隔离。
- PG18.6匹配pg_trgm尚未确认安装；主线扩展安装调用在本机凭据暂存ACL被拒，未发远端，当前不启动DB或应用，不绕过。

## current_remaining

本机Windows真实隔离PG18.6的HTTP／普通升级证据已取得；目标仅PG18.6工具安装、pg_trgm未确认，独立18432集群／TLS角色／137升级／实际读写与持久性未执行，ACL阻断；旧PG14／PG100／原API不动。

## 本轮实际验证与仍未验证

真实本机Windows隔离PG18.6 HTTP85＋unit14合并latest99通过，非全部回归重跑；目标未初始化数据库／CA或启动服务。 统一数字及准确输入以[最终回执](<../../quality/evidence/batch-round-169/169-final-verification.json>)和[验证说明](<../../quality/169-batch-functional-verification.md>)为准。

原生Linux／真实cloud／model／TG／平台／正式Android仍未执行；目标仅工具安装，DB／CA／应用未初始化，部署受本机凭据ACL阻断，不绕过。浏览器daemon失败、无媒体；SSR不是交互证据。所有23正式包保持open，未把源码审查当业务测试。
