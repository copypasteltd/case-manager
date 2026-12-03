# 184：当前runtime配置投影与调用方一致性验证

| 范围 | 完整批次检查 | 不可外推 |
| --- | --- | --- |
| 共享投影 | 5knownreason安全下一步/unknown不回显、loading/error/malformed无options、完整Me＋会话＋epoch basis一致/变化失效 | 不推断安装／Provider／MFA、不自动配置或代选 |
| Web实际调用方 | 摘要与profile选择／Plan/Organization引用／发送／TG一致gate，旧callback拒绝，原pendingpayload/key保留，readreconciliation独立 | 不修改后端逐次授权／写入协议／自动POST重试 |
| 移动专用hook | path/basis/epoch/revision-before-effect隐藏、迟到回复拒绝、scope清理，全部Composer调用方使用当前options | 不全局替换useRecord，不冒TalkBack/小程序真机签署 |
| 客户端构建 | fullWeb/mobile/pure/adapters/type/Webminiappbuild、准确包来源与独立验包 | AndroidJSAPK延期；localprofile不冒平台发布 |
| 来源与当前状态 | 初始／修复源码先齐后seal，各次执行边界、当前181／历史证据保持 | 不以总通过数关闭34OPT／23GAP |

## 初始与集中修复来源

initial源码3056份，SHA `d14bfa9f70e05e6c833d28c8fdd9291ad6032e43b95a8e459a26f225b6e038de`。首轮类型／移动基础558／共享优化104／导航30／native适配14／home53／初始化14／Web构建通过，Web793pass／1fail：runtime读取错误的通用ErrorNotice直接回显原Error.message，与固定公开文案约束不符；不把该失败删成通过。Windows工具26组537发现＝533pass＋4Linux-onlyskip，单独来源。

限定源码复核另外确认客户端意图关联问题：TG预授权A提交后，父表单同profile编辑成B，A回执能更新或锁定B；不是服务器授权绕过。集中repair1只改6文件：Web与移动的Composer／TG子组件和调用方用例。完整准确composer generation阻断A→B→A旧回调；发送前固定原body/key，回执只针对原body验证；原run/client-message ID保留供显式只读核对，不能自动按新输入重发。runtime错误固定公开说明，原始payload与请求编号不替换。

repair1源码3056份，SHA `8d60486e58defb0df0baf1d8a2b9b6842e8d32bfa6b667589d36967f53659392`，所有实际结果需读取各定向复验回执，不能从首轮通过推断修复后全量重跑。原生SSH验证因vault锁定在凭据返回前拒绝，未连接服务器。此项与源码／本机检查分开，不算测试通过。

## repair1定向复验与交付层

- 类型检查通过；实际移动AST／原生primitive适配17条通过；Web新增调用方回归14条全部通过。
- Web整批实际797pass／2fail（共799）：两条均位于未改动的API计时文件，其中一条超出默认5秒后，后一条计数断言受影响。原失败保留；独立重跑同一API文件7条通过，未改API源码、断言或全局超时。汇总是**799覆盖，非全799一次新通过**，没有用选跑覆盖删除失败。
- Web构建通过，准确本机Web ZIP为82文件，SHA `3fcd086f82de01ce4be5662a97bef0f185e27313b8787fd08de13451dd7c334b`；不是新Linux服务器包，不部署。
- Windows WeChat／Douyin两个local-profile构建均触发600秒子进程限时，限时后终止自有进程树（taskkill返回0）；完整回执耗时672.094秒包括来源校验／清理，并非600秒内完成。日志停在Webpack setup阶段，未给出完成产物，不采用旧dist、不记通过。原生Linux补验因vault锁定未执行。
- 原生服务器构建／新包独立验包没有执行；183服务器包身份保留，当前181部署、配置与观测off不变。后续须解锁凭据库并使用准确封存输入，不能用旧包或虚拟化环境替代。

台账采纳后又实际执行`test_current_state`、`test_development_wave`、`test_optimization_batch184`三组45条全部通过、0skip，来源仍绑定repair1封存；它们不冒原生服务执行。最终准确源码／Web包／历史来源／生成投影及新文档链接完整性检查通过。

## 本机实际界面观察

已封存initial实际组件在loopback合成GET接口下观察ready、recheck、denied、malformed及held-intent-unknown。重新核对／无权／不完整时旧任务选择框隐藏，原请求只读结果核对入口保持；业务写请求计数0。BrowserSkill自有会话peli与loopback服务已关闭；本次daemon启动因已有daemon而拒绝，保留用户既有daemon，不擅自停止。一次导航缺少新观察token被拒绝，重新sync后确认页面状态再进行，未重放已完成动作。initial截图不是repair1复观测。repair1又在自有fusa会话复核held-ready、recheck、error、malformed和held-unknown：原消息与编号保留，固定错误说明可见、旧任务选项隐藏、原只读核对入口保留，业务写0；自有会话／loopback服务／本次前台daemon均已关闭。两次最终未知状态截图像素一致属相同可视结果，各自捕获来源分别保留；均不冒真实模型／TG／平台或读屏验收。

[首轮结果](<evidence/batch-round-184/clients-initial.json>) · [首轮工具](<evidence/batch-round-184/release-initial.json>) · [初始问题](<evidence/batch-round-184/184-initial-findings.json>) · [限定源码复核](<evidence/batch-round-184/184-current-runtime-bounded-review.json>) · [集中修复范围](<evidence/batch-round-184/184-central-repair-scope.json>) · [初始界面](<evidence/batch-round-184/184-browser-initial-verification.json>) · [原生延期](<evidence/batch-round-184/184-native-access-deferred.json>)。

本轮只允许准确读取动作手动retry，不自动改变配置／角色／MFA或任务标识。旧层摘要与原生业务/性能证明分别保留，不冒本批新执行；全局API／Session／collection／useCommand、后端/schema137、183构建键与当前181观测off均保持。
