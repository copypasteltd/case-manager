# 185证据解释 / Evidence boundaries

## 准确来源

- initial／repair1各3060份完整源码先齐后封存；初始SHA `b22ef7e1522ced62dfeb2f3a633b022e6d9709fb3d790710f665af3d4c1532f1`，repair1 SHA `d631707618e36ac87cc8dcaf1a3113354d59dd810d4586ff21938b80c821d80b`。原ZIP、首次3条失败和CLI拒绝不改。
- [首轮结果](<release-initial.json>)有27组588发现，其中impact47有3失败，其余通过／4Linux-onlyskip。根因为Windows路径ctime与句柄ctime语义不同；[只读实测](<185-readonly-file-identity-initial-diagnostic.json>)与限定源码复核相互区分。
- repair1只改planner与用例，影响组49条通过；最新27组590覆盖＝586pass＋4skip，**非全590一次新执行**。[实际CLI](<185-readonly-cli-probes-repair1.json>)8项通过，不带-B且应用脚本／缓存、输入目录均hash保持不变。最终台账／runner工具消费者46条全部通过。

## 计划不是执行证据

7份`185-plan-*.json`是实际stdout样本，均19目录项、not_run／not_assessed／automatic_reuse=false。plan_sha256可独立重算，但不能当成原生proof／fresh或reused结果，也不能交给shell直接执行其command hint。Linux4＋POSIX1需既有executor真正发现和全pass；AndroidJS构建政策延期、systemd现场无当前runner。

[最终工具回执](<185-final-verification.json>)只证明本轮只读计划工具与其测试／CLI来源；不代表所列测试义务实际执行。不新建server／四端包或部署，184应用、183服务器包和184Web包保持原身份；184miniapp超时与原生SSH延期原记录保留，当前181／obsOFF不变。

## 辅助文件

此目录的helper是本轮原运行脚本的证据副本；实际位置在仓库父目录`.ops/`，路径推导依赖原位置，不能直接在此目录执行。复现须审阅后恢复到准确位置、使用新attempt／输出文件，不能覆盖旧证据。初始CLI probe首个拒绝后立即终止；修复probe使用独立私有输入目录并验证无写，生成7个计划，坏pin仅保留拒绝状态。

[验证说明](<../../185-batch-functional-verification.md>) · [使用指南](<../../../operations/20-readonly-ci-impact185.md>) · [最终完整性](<185-final-source-and-delivery-checks.json>)。无浏览器、服务、原生PG、SSH或虚拟化调度；32partial／2pending OPT13,28／23formalopen／8draft，noTLS／既有权限／PGpoolworker参数变更。
