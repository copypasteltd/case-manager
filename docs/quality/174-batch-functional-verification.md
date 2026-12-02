# 174完整批次验证登记（实际本地回执／未部署）

## 结论与边界

[174最终汇总](<evidence/batch-round-174/174-final-verification.json>)为passed=true、deployed=false，绑定各attempt、原receipt／log SHA及精确source。全六任务source／consumer／fixture／tool已齐，initial与repair1各封2981份source；首轮失败未覆盖。**客户端、工具、runtime及产物检查是本轮实际执行，不是173结果冒充；也不等于target安装、production ready或业务正式验收。**

当前target仍为172：r-d941ed5727b0809c57dffe50／local-server-172／schema137，operation128ef452b2154df5854608b329e819b4 committed、无pending，依据[172原回执](<evidence/batch-round-172/172-final-verification.json#L858-L895>)，不是本文新目标探测。173未来unit／工具未安装；[173 DB basis／overall unknown](<evidence/batch-round-173/173-final-verification.json#L1-L18>)不因部分ready或174本地pass提升。174未部署，不自动修改服务、既有path modes、TLS或数据库，无schema／API变更。

依据：[174计划](<../development/174-batch-code-plan.json>)、[开发说明](<../development/174-batch-functional-closure.md>)及[有限使用／CLI](<../operations/12-navigation-evidence174.md>)。

## 封存、首轮失败与集中repair1

| attempt | 原始封存 | source_sha256 | 后续事实 |
| --- | --- | --- | --- |
| initial | [seal](<evidence/batch-round-174/freeze-code-initial.json>)／[原ZIP](<evidence/batch-round-174/code-wave-initial.zip>)，2981source | `485ca92f31621aa6560e0e273a8154123d459a7a89127376a923fb24611cb346` | code_wave_complete后才统一checks；clients通过，tool batch有失败 |
| repair1 | [seal](<evidence/batch-round-174/freeze-code-repair1.json>)／[独立ZIP](<evidence/batch-round-174/code-wave-repair1.zip>)，2981source | `92edd6d157ff12beea759560ffc3892727a996450fdcbb5b84c41691bde36380` | 收齐首次结果后集中修复，seal后只重跑受影响future／history；客户端输入不变 |

[首次tool回执](<evidence/batch-round-174/release-initial.json>)整体passed=false：[future19中13 errors＋2 failures](<evidence/batch-round-174/174-initial-findings.json#L15-L26>)、history13中3 errors＋2 failures，分别保留4／8通过，不写成全部通过。初始[实际CLI拒绝](<evidence/batch-round-174/174-initial-CLI-refusal.json>)也保留。

[native Windows stat probe](<evidence/batch-round-174/174-windows-stat-diagnosis.json>)证实同一未变文件的path lstat ctime为creation、handle fstat ctime为change，dev／ino／size／mtime／birthtime及nlink共同字段相同。repair1仅改[future source](<../../app/scripts/future_attempt.py#L114-L141>)、[future cases](<../../app/scripts/test_future_attempt.py>)、[history source](<../../app/scripts/evidence_history.py>)及[history cases](<../../app/scripts/test_evidence_history.py>)四文件：跨API只比共同稳定字段，各API自身before／after仍保完整stamp（含各自ctime），并复核原字节；不是忽略文件drift。

## 实际执行结果

下列是原回执聚合，不是本docs-only交付新跑命令；fresh为本174实际执行，repair1不变输入沿用initial结果不算再次执行。

| 组 | 实际结果 | 回执／限制 |
| --- | --- | --- |
| types／客户端 | typecheck通过；Web724、mobile554、optimization92、navigation30、nativeAST3、home53、initialization14全通过 | [clients initial](<evidence/batch-round-174/clients-initial.json>)；nativeAST不等于Android JS bundle／APK |
| 客户端构建 | Web／WeChat／Douyin构建通过 | [clients initial](<evidence/batch-round-174/clients-initial.json>)；不等于平台发布或真实小程序验收 |
| 初始工具非失败组 | release发现108，104通过／4 Linux-only skip；bootstrap55、manifest／runner15、PG CI20、state22、static10、component13、wave7通过 | [release initial](<evidence/batch-round-174/release-initial.json>)；Windows不证明被skip的Linux release能力 |
| 受影响repair1 | future20、history17通过，0skip | [release repair1](<evidence/batch-round-174/release-repair1.json>)；不抹去首轮19／13的失败 |
| 隔离native Linux | future20、history17、runner15、state22、wave7通过，全部0skip | [native Linux repair1](<evidence/batch-round-174/native-linux-repair1.json>)；uid1000、无本地虚拟化、不触production services／DB；不是全release／bootstrap重跑 |
| runtime | 77新执行通过，exit0、source unchanged | [runtime repair1](<evidence/batch-round-174/runtime-repair1.json>)及[汇总计数](<evidence/batch-round-174/174-final-verification.json#L259-L269>)；不是复用旧77或真实model acceptance |

六任务对应范围：C174-01 Promise-aware固定反馈／pending抑制／显式retry／hide迟到失效；C174-02 projects／requests白名单state URL及异常default；C174-03仅RAM四字段位置、owner失效与fresh读取；C174-04显式>=175 opt-in对象证据；C174-05显式local pinned history；C174-06 consumer／manifest／runner与174输入绑定。案例通过只覆盖声明源码及consumer，不扩称所有列表、所有导航或真实四端完整业务。

## 实际synthetic CLI与history

- [future CLI五文件回执](<evidence/batch-round-174/174-content-CLI-synthetic.json>)：synthetic175 seal／verify／restore均exit0，raw bytes exact且full digest一致；已有restore target exit2拒绝。manifest SHA为`265384df524bfa62cb7684e9e45556d36a23fa7872dd921369f6592f2875b32f`。临时source／store／restore已移除，未写checkout或旧证据，不是真实175应用attempt。
- [history CLI回执](<evidence/batch-round-174/174-history-CLI-verification.json>)：五个显式source声明、固定SHA＋JSON Pointer、[JSON输出](<evidence/batch-round-174/174-history-index.json>)／[Markdown输出](<evidence/batch-round-174/174-history-index.md>)，输入前后SHA不变；其中缺本地记录为synthetic unavailable_local，remote_availability未评估，不晋升current state，不是完整freeze catalog。
- 首个history request误用保留local路径，path_not_public、未输出成功；保留[原request](<evidence/batch-round-174/174-history-request.json>)及[拒绝回执](<evidence/batch-round-174/174-history-CLI-request-refusal.json>)，另建[更正request](<evidence/batch-round-174/174-history-request-repair1.json>)，不改旧请求制造通过。

## 实际browser：有限、受控、synthetic

[首轮browser回执](<evidence/batch-round-174/174-synthetic-browser-verification.json>)与[独立返回／拒绝回执](<evidence/batch-round-174/174-synthetic-browser-return-verification.json>)记录实际源码组件＋隔离loopback synthetic API：active→draft时URL／select同步，分页20→40；详情被拒绝时backlink仍为active，返回list的URL／select正确；[fresh /me／list请求顺序](<evidence/batch-round-174/174-synthetic-return-requests.json>)保留；list denied呈安全error／retry且旧row为零。

五幅新图：[active](<evidence/batch-round-174/synthetic-project-list-active.png>)、[draft](<evidence/batch-round-174/synthetic-project-list-draft.png>)、[footer](<evidence/batch-round-174/synthetic-project-list-footer.png>)、[detail return](<evidence/batch-round-174/synthetic-detail-return-source.png>)、[read denied](<evidence/batch-round-174/synthetic-project-read-denied.png>)。

real pointer API报no quads，因此实际互动使用guarded observed DOM scripts，不伪称原生点击。最初await rAF script timeout，后续snapshot仍list，未盲目重放或把该次算返回通过；后来的独立返回回执不改写原限制。没有exact native／mini scroll pixel证明；没有Android新JS／APK或production业务数据／正式approval journeys。两个owned session及loopback servers均已关闭；不动现有非owned daemon。

## fresh五组件产物与独立验包

[最终汇总的build／compiler记录](<evidence/batch-round-174/174-final-verification.json#L360-L470>)绑定fresh platform、agent-native、status-bridge、Web、runtime五组件及五条exit0 compiler commands；**不是173的reuse／zero compiler commands**。同一archive已在[独立native Linux验包](<evidence/batch-round-174/174-independent-inspection.json>)中通过，uid1000，未部署／未触production services或DB。

| 身份 | 精确值 |
| --- | --- |
| release／schema／files | `r-b60f2f92b885f09d4d382efd`／137／887 |
| manifest SHA256 | `b60f2f92b885f09d4d382efd54ab7da130c79d5247df5a3f916021eb2bbe009c` |
| archive SHA256 | `784468f2c2f9b616935186c4bac4c69703c32a0ac9f7640e7307f119c72c951c` |

保留两个独立失败：[preinspection wrapper误套173 zero commands](<evidence/batch-round-174/174-preinspection-wrapper-failure.json>)，当次根本未调用inspect；随后[本地inspect540秒timeout](<evidence/batch-round-174/174-independent-inspection-timeout.json>)，partial输出及archive/source unchanged保留。最终成功来自同SHA archive的独立native Linux检查，不把timeout或wrapper失败改写为成功。

## 未覆盖与保留范围

q、姓名／名称、标题、金额、人员、正文、表单、凭据、opaque cursor、records、authority永不navpersist；返回只是RAM数字位置意图，fresh /me／list失败不回填旧事实或权限。当前browser只证明上述有限路径，不从codec单测推出所有consumer无泄漏。future producer无parent inheritance／GC／旧ZIP migration，history无全档扫描／remote fetch或push／状态晋升。169–173原证明、174两attempt ZIP、九freeze、旧APK／tags与首次失败均保留，不以新工具追溯制造迁移成功。

23正式包open、8Skills draft；OPT15／32／30／31有限软件证据不关闭全部34OPT、不代表accepted或正式业务完成，状态计数仅由root按pin的current-state管理。公司制度、复杂Office、真实provider／model／cloud／TG／平台及业务正式验收仍open；Android新JS／APK deferred。禁止Docker／WSL／VM／emulator；noTLS／HTTPS／CA、无existing mode／permission变更、无PG／pool调大。本次仅编辑三份指定文档，不运行tests／compile／format／build／network／SSH／vault，不编辑README／AGENTS／app／plan/state/raw。
