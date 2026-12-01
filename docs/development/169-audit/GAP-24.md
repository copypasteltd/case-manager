# GAP-24 — 生产部署与发布工程（169盘点）

- **acceptance_state:** open
- **verification_state:** partial（所列本机验证已执行，正式／外部验收开放）
- **本轮代码归属：** C169-04／05／06（发布兼容与local-server部署进行中）

## 依据与覆盖

本记录将[168对应只读审查](<../168-audit/GAP-24.md>)、[168批次交付及修复结论](<../168-batch-functional-closure.md>)和本轮负责人确认的代码／部署变化分开。既有路径为明确复用的源码证据，不宣称169再次逐分支审计、重跑历史用例或完成正式验收。

修复broker受管active symlink／Go trusted冲突并把broker_service.py作为第五个发布工具随包；支持显式私有IPv4／DNS、listen_address、HTTPS/API/可选HTTP端口和准确site模板，仍要求可信证书与HTTPS。

## implementation_locations

- [release](<../../../app/deploy/release>)
- [native](<../../../app/deploy/native>)
- [workflows](<../../../.github/workflows>)
- [build_candidate_164_server.py](<../../../app/scripts/build_candidate_164_server.py>)
- [telegram_config.py](<../../../app/deploy/release/telegram_config.py>)
- [config_file.go](<../../../app/backend/internal/telegram/config_file.go>)

### 169具体消费者／本轮重读位置

- [broker_service.py](<../../../app/deploy/release/broker_service.py>)
- [controller.py](<../../../app/deploy/release/controller.py>)
- [catalog.py](<../../../app/deploy/release/catalog.py>)
- [test_deployment_boundary.py](<../../../app/deploy/release/test_deployment_boundary.py>)
- [test_deployment_closure.py](<../../../app/deploy/release/test_deployment_closure.py>)

- [local_server.py](<../../../app/deploy/bootstrap/local_server.py>)
- [test_local_server.py](<../../../app/deploy/bootstrap/test_local_server.py>)

## 本轮处置与消费边界

- 主线最初SSH预检报告Ubuntu22、systemd249、Node20、PG14；后续已原生安装Node22.23.4／Go1.27.3／PG18.6但数据库／应用未启、不改默认工具；本记录未自行联网。目标拟仅API／Web／notification／subscription／report-export原生子集。
- 拟私网IP192.168.196.204:18443、API loopback18440、http_port:null，不抢占80／443；必须IP SAN与客户端受信CA，不用HTTP或TLS跳验绕过。
- PG14不兼容历史0035的UNIQUE NULLS NOT DISTINCT；另准备独立PG18，不改旧迁移、不动已有PG14。systemd249不允许broker启动。

- 第五helper及端点兼容源码／夹具已写；新增原pending下stage与repair-forward，精确失败target四pins／同DB／schema前缀，追加保留原old及≤16个superseded_targets，不改失败包配置／事件／维护门。
- 首装工具与17组合成夹具已写、未执行；runtime DB共用copypaste_app且与migrator分离，各服务OS用户独立。pg_trgm尚未确认；后续远程准备被本机凭据暂存ACL阻断，未发远端，不算业务检查失败、不绕过。

## current_remaining

本机发布69pass／4Linux skip、bootstrap24及最终137／806包构建／独立验包已通过；Local-server仅工具安装，未DBinit／CA／app启动，凭据暂存OS ACL拒绝暂停部署，待用户恢复权限。

## 本轮实际验证与仍未验证

发布69pass／4Linux skips，bootstrap24；最终r-c2f2fccde9c6468ba419fe26包137／806构建和独立inspect通过，未部署／Linux执行。 统一数字及准确输入以[最终回执](<../../quality/evidence/batch-round-169/169-final-verification.json>)和[验证说明](<../../quality/169-batch-functional-verification.md>)为准。

原生Linux／真实cloud／model／TG／平台／正式Android仍未执行；目标仅工具安装，DB／CA／应用未初始化，部署受本机凭据ACL阻断，不绕过。浏览器daemon失败、无媒体；SSR不是交互证据。所有23正式包保持open，未把源码审查当业务测试。
