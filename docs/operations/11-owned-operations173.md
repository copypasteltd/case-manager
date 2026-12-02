# 11：173 Owned 运维边界与人工 CLI

**当前：五任务源码已完成并封存 initial／repair1，统一检查与受影响复测已有实际回执；不是173目标安装手册或整体健康结论。** 本次仅更新文档，未执行 tests／build／compile／network／SSH／vault 或目标变更。实际数量与失败见[验证记录](<../quality/173-batch-functional-verification.md>)；源码建设见[闭包记录](<../development/173-batch-functional-closure.md>)。

## 当前目标仍为172，不是待重新 bootstrap 的空机

[172 最终回执](<../quality/evidence/batch-round-172/172-final-verification.json#L858-L926>)确认 `r-d941ed5727b0809c57dffe50`／schema137／`local-server-172`，操作 `128ef452b2154df5854608b329e819b4` 已 committed，无 pending，五 owned 服务 active-enabled；历史 vault-locked 不再是当前阻塞。

[173 shadow 只读实测](<../quality/evidence/batch-round-173/173-shadow-current172-readonly.json>)使用173源码观察当前172：真实 systemctl、SELECT 1 和内部 API ready 已观察，前后 identity 一致、选定文件不变；四普通服务 loaded identity 为 `selected-manifest`，但 DB unit basis 仍 `unknown`，因此整体 diagnosis.state 仍 `unknown`，不能将外层 `passed:true`当健康／部署通过。173工具及未来 unit 未安装，未 restart，未 bootstrap。另一次[真实 legacy observer 调用](<../quality/evidence/batch-round-173/173-legacy-observer-invocation-timeout.json>)上传和运行客户端均超时、无 stdout、完成未知；不能称 legacy 实机检查通过，不重放。

## 已实现动作与停止边界

| 动作 | 最小行为 | 必须停下的情况 |
| --- | --- | --- |
| `begin-plan`／`begin-owned` | 仅未来全新、明确内网 HTTP 的 owned 操作；前者零写，后者须 exact begin hash＋confirm，仅创建私有 receipt／空锚定 journal | 现有账号／目录／unit／drop-in／端口、已有 release/current、旧 receipt；无 adopt／reset API |
| `inspect-failure`／`resume-plan` | 同一只读 plan 路径；复核原 source／toolchain proof、receipt、事件链与库存，返回一个 step／account／plan hash | 坏链、孤立事件、source／OWNER／transport／prefix／工具版本或 binary／library／pg_trgm／launcher 漂移；legacy-unproven 不授权续跑 |
| `exact-step-apply` | 原 operation＋step＋新审阅 hash＋confirm；owned lock 内重算，每次只执行一个 checkpoint 后返回 | mutating started 无可信 complete 是未知副作用；不凭文件存在猜完成，不重放 secret／initdb／role；complete 仅核对，不再创建 |
| `diagnose` | `writes:false`，不进入会创建 operation.lock 的通用 locked 路径；默认15秒、允许1–60秒总 deadline，前后复核 committed/config/pointer/pending/gate、unit、DB 与内部 API ready | pending／maintenance 交回原 exact recover；漂移为 raced，超时为 timeout，provider 缺失为 unknown；不自动 restart／recover／安装或输出 env／密码／token |

## 未来 fresh HTTP-only 手工命令 grammar（仅示例，未在目标执行）

依据最终[bootstrap CLI](<../../app/deploy/bootstrap/local_server.py#L1088-L1149>)，不再由设计猜参数。仅在另行授权的**未来全新原生 Linux root 目标**上、工具与路径已独立审阅后使用；绝不对当前169／172环境运行。旧 `plan/dry-run/apply`仍走旧协议，不可拿来绕过 owned 的 legacy 拒绝。下列路径／hash／ID 都是需人工替换的占位，不是已安装路径或可直接运行的凭证。

```bash
BOOTSTRAP=/reviewed-source/app/deploy/bootstrap/local_server.py
PG_PREFIX=/opt/copypaste/tools/pgsql18.6-http2
# 允许前缀仅此项或 /opt/copypaste/tools/pgsql18.6；整个 operation 必须保持原选择。
python3 -I -B "$BOOTSTRAP" begin-plan --intranet-http --postgres-prefix "$PG_PREFIX"
# 人工审阅 fresh／writes:false／precondition 与 plan_sha256 后，才可另行确认：
python3 -I -B "$BOOTSTRAP" begin-owned --intranet-http --postgres-prefix "$PG_PREFIX" --plan-sha256 '<reviewed-begin-sha256>' --confirm
# operation_id 必须取自该次 begin-owned 的真实输出，不能预造。
python3 -I -B "$BOOTSTRAP" inspect-failure --intranet-http --postgres-prefix "$PG_PREFIX" --operation-id '<actual-owned-operation-id>'
python3 -I -B "$BOOTSTRAP" resume-plan --intranet-http --postgres-prefix "$PG_PREFIX" --operation-id '<actual-owned-operation-id>' --step serviceaccounts
# 仅当 executable:true，人工重审 step/account/pre/post/hash 后确认一个 checkpoint：
python3 -I -B "$BOOTSTRAP" exact-step-apply --intranet-http --postgres-prefix "$PG_PREFIX" --operation-id '<actual-owned-operation-id>' --step serviceaccounts --plan-sha256 '<newly-reviewed-step-sha256>' --confirm
```

[六个 step 字面值](<../../app/deploy/bootstrap/local_server.py#L696-L704>)依次为 `serviceaccounts`、`dedicated-toolprobe`、`private-layout-secrets`、`initdb-configunit`、`dbprovision`、`configfinalize`。第一项的五个账号是五次独立 checkpoint，每次都重新 plan／人工确认，不用旧 hash 创建下个账号；其余步骤也不自动串跑。仅 `dedicated-toolprobe` 是可在**原 pins 未变**时重新审阅的只读 probe；任何 mutating started／failed 缺 complete 均交人工，不以换工具修库后重绑。operation ID 必须32位小写十六进制，hash 为64位；退出0亦须审阅 status／executable，legacy-unproven 不等于可执行。只有人工明确接受 root-owned 真实文件系统根 mode0777 风险时才另加 `--allow-writable-filesystem-root`；该开关不修改权限，也不允许放宽子路径。

## diagnose 的人工使用和输出解读

依据[controller CLI](<../../app/deploy/release/controller.py#L910-L955>)；同样仅展示语法，**本轮未在目标执行这些命令，不代表173工具已安装**：

```bash
CONTROLLER=/reviewed-source/app/deploy/release/controller.py
python3 -B "$CONTROLLER" diagnose --intranet-http --expected-current '<reviewed-current-release-id>' --configuration '<reviewed-configuration-id>' --timeout-seconds 15
```

controller 示例保留同目录的完整 release-tools 依赖闭包；该源入口依靠脚本目录导入兄弟模块，不能直接加 `-I` 后仍假设模块可发现。bootstrap 源入口自行加入已审阅的 sibling release 路径，两者启动方式按实际源码区分。

固定九字段为 `LoadState/ActiveState/SubState/Result/FragmentPath/DropInPaths/After/Requires/NeedDaemonReload`。仅磁盘 fragment／选定 manifest hash／loaded dependencies 都匹配，且 `NeedDaemonReload=no`，普通服务 loaded identity 才能记 `selected-manifest`；`yes`、空或未知值均保持 `unknown`并给 `review-manager-unit-load`人工建议，前后变化是 `raced`。建议不是 daemon-reload／restart 授权。DB readiness 与 unit basis 分开，SELECT 1 成功仍不能证明 DB unit 来源；当前实现不会借此升级为整体 healthy，CLI 返回0也不表示健康。

## 四项 DB 依赖仅用于未来 package

[catalog](<../../app/deploy/release/catalog.py#L133-L158>)现已为 api、notification、subscription、report-export 四普通服务渲染 `After=network-online.target copypaste-db.service`及 `Requires=copypaste-db.service`。DB 不依赖自己，broker 与其他 worker 不顺带改变。当前172 shadow 仍见四 unit 的旧 `After=network-online.target`／空 Requires；新模板不等于现有 target 已启用。

打包仅生成 unit／工具字节；旧 package 的 exact-byte preflight 保留，不绕过、不自动替换当前工具／unit。未来安装或切换须独立授权与验证。portable 合同、Linux隔离 fixture 和只读 shadow 均不证明真实故障后 service restart 成功。

## 历史初稿与不变边界

initial 源封中的本组三文档为 source-only 初稿，当时“尚无执行结果／CLI 待确认”只描述该截止时刻；本页现依据实际回执更新，不改写 initial／repair1 seal 或原失败。173新包 `r-c04af28c665ade8715417b65`已组装并独立验包，887files／schema137，实际五组件复用、零编译命令。见[最终汇总](<../quality/evidence/batch-round-173/173-final-verification.json>)与[验包](<../quality/evidence/batch-round-173/173-independent-inspection.json>)；首次验包超时保留、后在新目录通过。它未在当前172安装，futureunit字节不等于已生效。

只用既定内网 HTTP，no TLS／HTTPS／CA；不改既有 mode／权限、当前 unit／工具、PG14、80／443 或无关服务，不调高 PG pool／DB 参数。systemd249 broker off；不调度本地 Docker／WSL／VM／emulator，不新增 monitor／timer／exporter／公开 health。23 formal packages open、八 Skills draft、Android JS／新 APK deferred；真实 cloud／TG／model／公司制度与完整旅程验收继续开放，不称34项全完成。
