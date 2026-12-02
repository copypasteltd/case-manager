# 177：准确兼容发布与独立核验（已执行，保留初失败）

[最终汇总](<evidence/batch-round-177/177-final-verification.json>)passed=true/deployed=true，当前release **r-cd0058a1f2acbd84cfb6e0ca**、configuration **local-server-177**、888文件/schema137。先全三任务/34OPT/23GAP/source-consumer-fixture-tool齐，再封存每attempt3006源码，统一检查、收齐失败、集中修复、受影响复验。

## 检查与修复时序

| 来源 | 实际结果 |
| --- | --- |
| [initial seal](<evidence/batch-round-177/freeze-code-initial.json>)／[工具](<evidence/batch-round-177/release-initial.json>) | release108发现/104pass/4Linux-only skip；bootstrap55、manifest23、future20、history17、175collector13、176collector29、assembly12、observer8、PGCI20、state25、static10、components13、wave7通过；owned-deploy11中4error/1failure |
| [repair1](<evidence/batch-round-177/freeze-code-repair1.json>)／[定向11](<evidence/batch-round-177/release-repair1.json>) | 仅fixture用exactUTF8bytes代write_text换行，零写断言仅拒mutationflags而允许O_RDONLY；Windows11通过 |
| [native修复发现](<evidence/batch-round-177/177-native-repair1-findings.json>) | Ubuntu Python无TestCase.enterContext，12个assemblyfixture准备失败、53通过；不冒native全过 |
| [repair2](<evidence/batch-round-177/freeze-code-repair2.json>)／[定向12](<evidence/batch-round-177/release-repair2.json>)／[native65](<evidence/batch-round-177/native-tool-contracts-repair2.json>) | ExitStack/addCleanup便携修复；Windows12通过；原生Linux65通过0skip，source不变、无productioneffects |
| [部署后拒绝](<evidence/batch-round-177/177-deployment-verification-repair2.json>)／[static诊断](<evidence/batch-round-177/177-postverify-static-diagnosis.json>) | 切换已committed，但observer额外要求旧site没有的immutable。资源原/gzip SHA、解压均正确，旧site只max-age31536000 |
| [repair3](<evidence/batch-round-177/freeze-code-repair3.json>)／[定向9](<evidence/batch-round-177/release-repair3.json>)／[native9](<evidence/batch-round-177/native-observer-contracts-repair3.json>) | 仅observer/fixture按真实legacy合同核对一年缓存，单列immutable=false，未改site；随后[DB文本诊断](<evidence/batch-round-177/177-postverify-database-diagnosis.json>)显示127.0.0.1/32与裸host预期不同 |
| [repair4](<evidence/batch-round-177/freeze-code-repair4.json>)／[定向10](<evidence/batch-round-177/release-repair4.json>)／[native10](<evidence/batch-round-177/native-observer-contracts-repair4.json>) | 精确loopback主机掩码规范化，只接受127.0.0.1/32、::1/128或裸host，拒宽网段/其他地址；Windows/native10通过 |

原生latest coverage为57条retained未受影响+10条fresh观察器=67，**不是67条完整重跑**。original false receipts与所有seal不改。artifact来源repair2 (01d656b263ee6daf0886f394c1b688de808bb1f5a655623d60a06e26a7f617dc)，current observer/tool source repair4 (e93d2e21b2a78a83ded78126372f7367235b9d9b393996dd1d79b4631a438aa1)；两个source不混同。

## 准确组装、计划与激活

[最终兼容组装](<evidence/batch-round-177/server-assembly-repair2.json>)：五176组件准确outputs/source/receipt/tool身份复用，commands=[]、compiled_this_attempt=false；仅四unit采用172准确字节、追加compatibilitymetadata及全source identity，新manifest cd0058a1f2acbd84cfb6e0ca03da98f88ec6e7b229299fbd452380e80e27a8aa，archive99af911b332791d5455353fbfbf441891cbe95ec28f561f5272d355fe19ce495。旧176/172包不修改。[独立native验包](<evidence/batch-round-177/177-independent-inspection-repair2.json>)non-root/888/schema137通过，非部署本身。

[零写计划](<evidence/batch-round-177/177-deployment-plan-repair2.json>)摘要4218b3d129fad064d2a3565076a276a997af18bd34a92e1eec0a4af4dce77aeb绑定fresh172 current/config/unit/site/tool/schema与identity-only clone；不lock或创建文件。[单次激活](<evidence/batch-round-177/177-activation-repair2.json>)操作675f8701415e4cb292041e73a1adad55committed，新configSHA bd4e8e94d5186625c73ec3d26478eb335cecf1abc30c27537773d3b58eeeb675。只stop/start四普通服务，DB不重启/不迁移；未执行故障回退，不把原controller rollback能力写为真实故障回退通过。

## 独立目标证据

[repair4只读目标核验](<evidence/batch-round-177/177-deployment-verification-repair4.json>)及[后续独立只读复观测](<evidence/batch-round-177/177-deployment-readonly-reobservation.json>)均通过：

- release/config/pointers精确、no pending/gate；DB/API/notification/subscription/report-export均active/enabled、NeedDaemonReload=no；全部75原运行服务保留，DBPID899938不变。
- 旧config7文件、installed6tools、四unit、site字节与mode/uid/gid/xattr前后相同，root0777未改；新config仅api.env的release/configidentity两行替换。
- Web/匿名API 200/no-store、internalready正确路由/health/ready、externalhealth404；3个静态原文/gzip SHA、解压、Vary与legacy一年缓存通过，immutable_directive_present=false如实保留。
- PG18.6、loopback18432/SSLoff、app与migrator均非提升角色，137迁移名称/hash完全一致；max80/shared128MB/fsync/full_page_writes/synchronous_commit on；pool/worker未调大。
- 结构化匿名请求日志使用准确新release/config、无rawpath/query/body。未以业务行或真实凭据演示，不证明完整业务签署。

观察器修复之后**未重新激活、未重组装应用、未重启服务或修改site**。root-owned审阅工具副本与installed172tools分别保留；artifact嵌旧observersource诚实留存，currentobserver独立pin修复源。

## 复用、媒体与未定事项

176功能与性能证据保留，不冒177重新执行。业务/components/schema/四端/runtime/Skills source精确未改，32partial/2pending（OPT13无调参收益、OPT28未知域名）、23formalopen/8draft。noTLS/HTTPS/CA、noexistingmodechange、noDocker/WSL/VM/emulator；Android新JS/APK/慢HTTP中途撤销/真实跨DB碰撞ID/公司/模型/云/TG/平台验收开放。匿名浏览器在创建session前因WindowsJobObject启动失败，[未生成新截图](<evidence/batch-round-177/177-browser-unavailable.json>)，原生HTTP证据不替代visual/businessacceptance。
