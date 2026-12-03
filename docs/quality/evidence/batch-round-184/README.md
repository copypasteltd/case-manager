# 184证据范围 / Evidence boundaries

- `freeze-code-initial.json`／`code-wave-initial.zip`和`freeze-code-repair1.json`／`code-wave-repair1.zip`是两次3056份完整来源封存；首次检查前或集中修复齐备后封存，不能改写。
- `clients-initial.json`保留首轮Web793pass／1fail与其他客户端通过；`release-initial.json`为26工具组533pass／4Linux-onlyskip。
- repair1定向类型／原生primitive与移动AST17／Web构建通过。Web并行批次797pass／2fail原记录保留；两条是未改动API计时文件（超时及后续计数断言），该文件独立7条通过，未改API、断言或超时。799覆盖不是全799一次新通过。
- Web ZIP仅准确本机Web构建，82文件；不是完整Linux服务器包。WindowsWeChat／Douyin均600秒限时失败并终止自有进程树，完整回执总耗时包含来源检查与清理；不采用旧dist。
- `184-local-verification.json`中passed仅限`verified_local_client_coverage_only`；`all_declared_native_validation_complete`为false。vault锁定在凭据返回前拒绝，未连接SSH；新服务器构建／独立原生验包没有执行。183准确包不能重标184。
- 初始与repair1的BrowserSkill会话／loopback合成GETfixture分别保留，业务写0；自有页面、临时服务和本次前台daemon均关闭。截图不代表真实模型、TG、平台或读屏签署。
- Python／JS／shell文件是本轮辅助原文的证据副本；原运行位置为仓库父目录`.ops/`，路径解析依赖该位置，不能在此目录直接执行。复现时应按源代码审阅后放回对应原位置。`prepared-native-*-NOT-EXECUTED.sh`还含明确占位符，且不是已完成运行证明，不得直接重放。
- `184-final-local-source-and-delivery-checks.json`检验准确源码／Web包／台账／投影／历史边界；后续实际受影响工具用例有单独记录。不把私有日志路径或helper复制当作新应用源码、原生执行或部署证据。

当前181／观测off；32partial／2pending OPT13,28／23formalopen／8draft，Android新JS／APK及真实配置与业务签署开放。禁Docker／WSL／VM／emulator，无TLS／HTTPS／CA或既有权限、PGpoolworker参数变更。

[验证说明](<../../184-batch-functional-verification.md>) · [本机回执](<184-local-verification.json>) · [准确Web清单](<184-Web-artifact-repair1.json>) · [最终完整性](<184-final-local-source-and-delivery-checks.json>)。
