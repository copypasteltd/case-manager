# 172候选完整优化波（设计，尚未实现）

依据[170方案](<170-comprehensive-optimization-plan.md>)与[34项积压](<170-optimization-backlog.json>)，在171准确产物／验证／部署收口后推进。本文是只读盘点的设计记录，不是已实施、已测试或已启用的声明；schema保持137，四端／八源Skill／TG范围及五项exclude不变。

## A. 人用能力与准确结果：五个完整任务

1. **OPT18／21软件部分：能力分层及safe reason字典**。复用RuntimeOptions、profile／Skill release事实；按源码支持、候选、安装启用、当前会话可用区分，未知明确unknown。共享contracts与Web／shared-mobile解释一致，不改MCP filter，不自动启用provider。
2. **OPT19：可信结果只读证据投影**。当前权限下串联意图→准确来源→工具receipt→operation／正式version→待人动作；succeeded不等于业务completed，queue accepted不等于delivered。不改执行器或自动采用输出。
3. **OPT20：逐draft恢复资格与阶段解释**。从现有recovery／upload／scan／promotion／commit／initialization状态投影；interrupted保持待对账。只读解释，不重写扫描、恢复或初始化授权，不续用旧run批准。
4. **OPT22／23软件部分：按操作Office能力矩阵与字面模板覆盖**。区分读取／提取／创建／准确unit编辑／恢复；模板对应准确revision／hash，微信／抖音保只读，制度与真实样本采纳继续external-open。
5. **OPT24：已知生命周期屏障和释放证据导航**。准确draft／version／plan关联恢复、放弃、观察批准、执行和absence receipt；放弃不等于空间释放，unknown不得猜删。

候选实现只新增additive读schema与投影；backend做权限／当前版本／无副作用用例，共享contract做完整状态和未知／拒绝正反例，Web和shared mobile均接入。生成API文件和大入口由主集成统一修改，agent各有独占文件；全部源码、调用方、fixture和工具齐后才封存、统一检查。真实provider凭据、systemd255、公司制度不纳入软件闭合。

## B. Owned部署续接与普通服务诊断：三个任务

### B1. Owned phase＋来源策略／工具证明＋事件链（OPT26）

主来源：[bootstrap](<../../app/deploy/bootstrap/local_server.py>)。保留plan／apply，加只读inspect-failure与anchored journal校验；receipt additive协议owned-resume-v1、operation_id、source_policy_sha256、toolchain_proof_sha256、event head/count、failed_step／next_step。

事件位于STATE/events/operation-NNNN.json，canonical JSON、O_EXCL、fsync、previous_sha256链；只认receipt锚定tail，不采纳孤立未知事件。来源策略固定source_sha、OWNER、transport、PG prefix、字面ports、owned targets和no_tls／no_existing_permissions_changed。工具证明固定PG版本／binary hash、pg_trgm.control及launcher／服务身份观察。source／策略／toolchain漂移、未知path／unit／drop-in、已有release/current或既有权限不符都拒绝，不adopt／reset／overwrite。

阶段：fresh只读→incomplete→step_started→step_complete→complete；失败记录准确step，不猜完成。HTTP分支不生成TLS／CA，schema不变。

### B2. 只读resume-plan＋exact-step-apply及169事故夹具

同[bootstrap源码](<../../app/deploy/bootstrap/local_server.py>)及[原bootstrap用例](<../../app/deploy/bootstrap/test_local_server.py>)；CLI／package消费新协议，release仅消费完成receipt，不能以bootstrapreceipt替代release adoption。

inspect-failure只读返回operation／phase／last_event／failed／next／ownership exact|legacy-unproven|unknown／hash／拒绝原因。resume-plan锁外重验receipt／journal／inventory，返回exact pre/post、source／toolchainhash、plan_sha、writes:false。exact-step-apply须相同plan hash＋step＋confirm，在锁内重算且只执行一个step，追加started／completed／failed，不串跑后续，不启app units。

169事故夹具复现“五OS账号之后、DB/initdb/secret/config/unit之前”旧libpq14失败、新隔离PG18工具证明；旧receipt只标legacy-unproven，不能自动adopt。验收包括漂移／未知ownership拒绝、重复步骤不重复账号／initdb／secret／role、HTTP绝不TLS／CA；不在真实169环境重bootstrap。

### B3. 普通service DB依赖与有界诊断（OPT29）

来源：[catalog](<../../app/deploy/release/catalog.py>)与[controller](<../../app/deploy/release/controller.py>)；只覆盖显式DB-backed的db／api／notification／subscription／report-export。未来精确activation的staged unit增加固定After／Requires=copypaste-db.service，不从环境变量猜依赖，不直接改当前单位。

复用maintenance／事件链，做按需bounded readiness：DB unit／ready、准确release/config和affected units。late DB start等待／报告，短断／workerrestart只处理准确owned affected units；unknownunit／drop-in／identity不符则停止留证。不reboot／不重启无关service，不新增monitor/timer/exporter/alert或公开health，不改CP_OBSERVABILITY_*，ConsumerLag仍只是只读helper。

## 执行顺序与未定项

171先准确收口且保留其失败。下一轮主集成依据实际源码再定ownedfiles／schema、锁和API消费者；不把本设计直接视为确认实现。A／B可分两个完整源码波，避免以泛文档替代应用建设。页内集合／CSV／调度／PG参数的OPT09–13保持测量门，不凭低流量观察增加索引、缓存、连接池或worker。OPT15–16／32另行盘点；CF和公司政策依赖不阻止不依赖它们的软件波，但也不虚构已配置或已验收。
