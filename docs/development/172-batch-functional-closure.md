# 172：人用能力、准确结果与草稿阶段解释（本地验证，未部署）

> **当前172已准确部署并完成后验核对。** 172已在密码库解锁后准确部署：release r-d941ed5727b0809c57dffe50／schema137／887files，configlocal-server-172／sha71a98e7f37056039ae2811794e28ed43c6af61f55d4d04779eb7818d2a950699，operation128ef452b2154df5854608b329e819b4committed，无pending／maintenance。五普通服务active-enabled，75原运行服务保留；137migration摘要及runtime/migrator低权身份、HTTP200/internalready、公有health404、gzip/hash/Vary/cache核验。release-tools/site/units/priorconfig字节未改，新增独立config仅更新release/configlabels；零TLS/HTTPS/CA、零既有权限或poolPG默认变更。 [最终回执](<../quality/evidence/batch-round-172/172-final-verification.json>)。下文local-only/vault锁定说明保留其原时点，不代表当前状态。

本批按[完整代码计划](<172-batch-code-plan.json>)盘点全部34OPT、23有效GAP，以171已部署源码fe8004f为基线，完成六任务／六共享模块的source、consumer、fixture与tool，按initial／repair1／mapping-amendment封存后统一检查。最终2961source已本地验证并构建、独立验包，**172未上传／activation，线上仍171release/config**；schema137、八源Skilldraft、23正式包open。准确结果见[172本地最终回执](<../quality/evidence/batch-round-172/172-local-final-verification.json>)，原source-only初稿的验证计划保留时序，不替代最终结果。

## 六个任务及范围

1. **C172-01／OPT18、21软件部分**：共享当前RuntimeOptions解释。只称当前接口已返回的可选配置，源码支持／candidate／完整installed清单／provider在线未返回则unknown；统一5个safe reason及unknownfallback，不从空列表猜未安装。
2. **C172-02／OPT19**：共享run证据摘要，将运行阶段、outcome声明、专用业务回执和待人动作分开。succeeded或outcomecompleted不独立证明完整业务完成；公开Run没有通用工具回执时明确未观察，已有专用组件继续负责准确导航和当前权限读取。
3. **C172-03／OPT20**：逐draft阶段和恢复选择解释，复用原makeFileRecovery选择规则，不改变服务端重验。interrupted待对账，changed原授权不继承也不拦新授权，abandoned是屏障而非删除。无Run／Conversation／actor只说明观察阶段，不承诺可恢复。
4. **C172-04／OPT24**：已知生命周期plan→item→当前generation→该itemGET的absence回执；分页未完是部分证据，取消不撤销既有成功，不输出猜测的释放字节，不将abandonboolean变成不存在的receiptid/time。
5. **C172-05／OPT22、23软件部分**：操作层Office读／提取／创建／unit编辑／恢复与准确字面模板覆盖。补Web原无更新权时可尝试只读workspace的入口；平台写入能力仍用原adapter，微信／抖音只读。模板绑定准确id/revision/contenthash，只说明当前选择而不反向归因既有项目；不读URL、不插值、不造Office或公司制度采纳。
6. **C172-06／OPT16、30、31、33、34限定子范围**：根入口接线、两端共享fixtures、旧secretary完成词汇纠正、完整clientcollector声明与真实验证文档。新代码不是新安装／启用／正式验收，不重新运行无关后台逻辑。

## 未改动与未定项

- 无新endpoint、生成API或DBmigration；所有普通恢复、scan、promotion、commit、模板初始化、retirement命令及MFA规则保留。
- 无真实provider／broker255／complexOffice样本／公司制度／Android新APK或平台发布证明；模型正文不能生成trusted links或authorizations。
- OPT09–13测量项不凭低idle快照调参；OPT26／29owned阶段续接与普通服务诊断留下一独立完整源码波。CF／TLS由用户后配，本批零TLS／HTTPS／CA、零既有权限改变。
- 不使用Docker／WSL／VM／模拟器；只关闭自有browser／临时进程，保留既有服务和用户页面。

## 验证计划

封存全批源码后统一执行workspace类型、Web全部用例、sharedmobile全部旧用例与新6模块suite、Web／微信／抖音构建，以及受影响collector契约。每项保留source／archive／terminalexit／日志摘要；初次失败收齐后集中修复、再次封存，只复测受影响项。backend／runtime执行器未改，以171准确回执明确复用，不冒称全仓重跑。最终构建与独立验包另行回执；在真实verification之前171服务不切换。


## 本地最终收口（不提升部署／正式验收）

- 实际Web701、移动原有554＋新六模块92＋home53＋initialization14，类型及Web／微信／抖音构建通过；manifest9／state20／wave6通过。初始失败与affected-only repair保留，不称全仓新回归。
- 最终[2961source seal](<../quality/evidence/batch-round-172/freeze-code-mapping-amendment.json>)的source SHA-256为a7885d2f144e5d43ec76ed53b58777a62a0d7ae011507438f2252b946fc95d7c。[exact复用证明](<../quality/evidence/batch-round-172/172-reused-backend-runtime-inputs.json>)核对954包输入＋35非包full-freeze输入，171native164／runtime77未重跑。
- 新包r-d941ed5727b0809c57dffe50／887files／schema137已构建及[独立验包](<../quality/evidence/batch-round-172/172-independent-inspection.json>)，完整manifest／archive identity见[本地最终回执](<../quality/evidence/batch-round-172/172-local-final-verification.json>)和[predeployment回执](<../quality/evidence/batch-round-172/172-predeployment-verification.json>)。
- 保留最初Web TS6307 transitive includes及Office form error，收齐后集中repair1；[16项GAP映射修订](<../quality/evidence/batch-round-172/172-gap-mapping-amendment.json>)改回original170依据、重新seal，application inputs未变。[collector早于seal失败](<../quality/evidence/batch-round-172/mapping-verification-invocation-failure.json>)与[repair1 host重启unknown／partial build](<../quality/evidence/batch-round-172/build-repair1-interruption.json>)不改成通过；最终新output属于mapping-amendment。
- [vault锁定记录](<../quality/evidence/batch-round-172/172-deployment-paused-vault-locked.json>)发生在SSH前；没有172上传／activation。既有[fresh只读baseline](<../quality/evidence/batch-round-172/172-preactivation-readonly.json>)记录75运行服务、无target write，线上身份仍r-c1d3e58479d3c1880690524a／local-server-171。
- [四截图与工具异常边界](<../quality/172-batch-functional-verification.md#本地最终结果准确回执口径>)只覆盖171匿名登录及隔离合成source组件，不是生产业务旅程。受管foreground恢复、click一次后sync确认效果且未重放，owned会话／loopbackserver／daemon均关闭。
- [current-state](<../delivery/current-state.json>)为172verified_partial／25partial9pending，deployed层不提升。23formalopen／8Skillsdraft、AndroidJS／新APK、broker249、cloud／TG／model、复杂Office／policy继续开放；[173后续波](<173-owned-operations-wave-design.md>)仅设计，未implemented。
