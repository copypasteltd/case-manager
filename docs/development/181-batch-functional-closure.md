# 181：180优化组件准确兼容交付（已部署并独立核验）

[最终回执](<../quality/evidence/batch-round-181/181-final-verification.json>)固定当前目标：**r-bb05ec0a483ec096175bf0ec / local-server-181 / 888文件 / schema137**。操作bb4daf7aac674206ab0bb67a3eaf7a3b已committed，无pending/maintenance gate、双指针一致；[内网HTTP](<http://192.168.196.204:18480>)服务可用。新配置SHA05f385dc23c88fc887f30e99a4286a0774f306ed6d99a3e200892a66cc9a3df1。

## 完整批次与准确来源

按[三任务声明](<181-batch-code-plan.json>)完整盘点34OPT/23GAP，组装、plan/apply、独立observer及调用方/用例/工具全部齐后[封存3033源码](<../quality/evidence/batch-round-181/freeze-code-initial.json>)，source68d28784ce444424bf643f11da955316860e02c57c2796caabd8878ae88a1b08，再统一检查。21组Windows工具通过（release4项Linux-only skip保留），[原生Python80条](<../quality/evidence/batch-round-181/native-toolcontracts-initial.json>)通过、0fail/error/skip。

181没有重新编译或重新执行180业务测量。180的387个selected native结果、13测量及20/100页25/105→6客户端SQL仍是[准确复用证据](<../quality/evidence/batch-round-180/180-final-verification.json>)；不把安装普通应用代码等同真实公司业务签署。

1. [兼容组装](<../../app/scripts/compatible_release181.py>)验证准确180 build、source/组件receipt/所有outputs，复用五组件精确字节；仅选择当前177 manifest四unit字节，新加181 compatibility metadata和来源，生成新manifest，不改旧包或正常producer。commands=[]、compiled_this_attempt=false，888文件/schema137。[独立non-root Linux验包](<../quality/evidence/batch-round-181/181-independent-inspection-initial.json>)通过。
2. [零写计划与单次apply](<../../app/scripts/owned_deploy181.py>)先pin六个installed172工具再import，核对current177/configSHA/四unit loadedidentity/NeedDaemonReload=no/site/PG18.6schema137/DB设置及新目标不存在。配置预览只允许API两条发布identity变化，所有env观测开关必须absent或exactfalse，重复/true/invalid拒绝。原controller负责stage/activate(migrate=False)，无未知自动重放或新cleanup。
3. [独立只读核验](<../../app/scripts/verify_owned_deploy181.py>)用基线校对旧配置7文件、模式/owner/xattr、四unit、site、六installedtools、DBPID、完整原运行service集合、schema/roles/HTTP/gzip和新identity日志。源工具只放新root-owned目录，未替换installed172闭包；observer不是部署/修复工具。

## 实际执行与后验

[新鲜只读基线](<../quality/evidence/batch-round-181/181-target-readonly-baseline.json>)准确current177、75running、DBPID899938、root0777、旧配置7文件。新配置不存在且baseline不写盘/不重启服务。[零写计划](<../quality/evidence/batch-round-181/181-deployment-plan-initial.json>)SHA6dc9d215f109480263b18d2966e1eff0353ee7cc2cee685965510223e82ffb43，bind完整archive/current/config/unit/tool/site/schema；不取lock、不创建config/gate。

[单次激活](<../quality/evidence/batch-round-181/181-activation-initial.json>)在锁前/锁内重算同一plan，exclusive新配置只改API release/config两行，原控制器stop/start四ordinary service、切双指针、ready后commit。**无DBrestart/migration，无unit/site/installedtool替换或daemon-reload，旧路径权限不改。** 未执行真实故障rollback，不把原rollback能力写成故障演练通过。

[独立后验](<../quality/evidence/batch-round-181/181-deployment-verification-initial.json>)及[随后只读复观测](<../quality/evidence/batch-round-181/181-deployment-readonly-reobservation.json>)均通过：五owned active/enabled，75原running service全部保留、current仍75；DBPID899938未变；旧config/unit/tool/site及mode/owner/xattr相同，root0777保留；Web/匿名API no-store、internalready /health/ready、externalhealth404、三静态原文/gzip SHA/解压/legacy一年缓存；PG18.6/loopback18432/SSLoff/双非提升角色/137迁移名称hash/80conn128MB/durability三项on。结构化日志准确新release/config、无rawpath/query/body。

## 观测保持关闭与部署身份

新binary包含179实际notification consumer观测支持，但API和worker env均维持absent或false，DB与consumer observation=false。安装不等于启用，不宣现场持续进度/heartbeat/独立告警或真实送达。原pool10/1/15s/PG参数与worker容量不调大。

Manifest bb05ec0a483ec096175bf0ecdfc9ae5516ffb44d763a79e7c8771f01969926f2；archive028fbe73b9413477c3dd33750a9adebd12ee285c91e3cea0f46668f8907f1e5a。当前181的组件内容源仍180，而封存工具/组装/observer来源181，分别保留不混同。

旧177及更早回执/ZIP/tag/迁移和历史失败原样保留。本轮没有新截图或完整四端业务回归，HTTP证据不冒视觉/公司签署。32partial/2pending(OPT13无调参收益/OPT28未知CF域名)、23formalopen/8Skillsdraft保持；noTLS/HTTPS/CA/existingmodechange、noDocker/WSL/VM/emulator，Android新JS/APK与真实公司/云/模型/TG/平台验收继续开放。
