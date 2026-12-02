# 176候选完整波：根据175基线的有界代码优化（设计，未实现）

本设计仅消费[175最终测量](<../quality/evidence/batch-round-175/175-final-verification.json>)与[实际分析](<../quality/evidence/batch-round-175/175-measurement-analysis-repair1-reparsed.json>)，不修改175封存或原始日志。175只记baseline，不是已优化；当前线上172、schema137，173–175工具／unit未安装。

## 1. 当前页文件presentation集合投影（OPT09）

混hold/head实际公司20/100页113/561次SQLclient，同项目133/661；每条原detail六能力、legal_hold/head/scope oracle一致。下一候选仅替换[当前页循环](<../../app/backend/internal/files/files.go#L135-L146>)，保主listquery、祖先活动过滤、排序、cursor和detail presentFile。以当前页<=100个ID、org/actor/channel/RunID重新joinfile/folder/project，集合读取项目可写、有效hold、原can_access动作；仅本次请求使用，不跨请求缓存授权。

合成字段须按原[短路条件](<../../app/backend/internal/files/files.go#L53-L65>)组合，原legal_hold不得被computedretentionhold覆盖；缺ID/多余ID/SQL错误一律失败或不可写，不能默认允许。需要明确观察时点：旧逐项查询本就多个statement，新集合为一个statement，不宣并发下完全相同时点。下次请求撤权/hold/项目关闭必须即时生效；mutation仍沿原服务授权，不信列表bool。

整批fixture复用17520/100/first-next/company/same-multi-project/trashed/head/hold/viewer/archive/revoke矩阵，原detail保oracle，新增empty/missing/duplicate/错误/同页顺序；测clientSQL是否不再随N线性。无EXPLAIN实证不加索引，无migration/API/客户端契约变化。

## 2. 不可变CSV字节复用与每请求当前校验（OPT10）

17516MiBfull重建196.48ms/80.60MiBalloc，64KiB完整下载256次fullrender56.42s/20632.38MiBalloc，512KiB32次7.13s/2579.06MiBalloc；1xwall不是CPU/p95。优先有总字节、条目、单条、inflight并发上限的private进程内bytecache，保持schema137；不先选migration138持久bytea。

每请求仍先[reportExportOwner](<../../app/backend/internal/finance/report_export.go#L84-L105>)＋[loadReportSnapshot](<../../app/backend/internal/finance/report_csv.go#L108-L124>)：原session/currentuser-org versions、report权限、source可读、expiry、rawJSONhash、JSON decode/protocol/scope全部不省。cachekey绑定org/export/snapshotSHA/csvSHA/length/expiry，值仅immutablebytes，不存Actor/session或已授权结果；hit不授予权限。miss经原renderer核全CSVhash/length/cap再publish，currenttoken不同拒绝或驱逐，不能换旧bytes。

chunk最多复制512KiB范围，不克隆全16MiB，cache底层slice不暴露可写别名。full下载首次独立全量copy后，周期检查可只省render但保全部currentvalidate并比初始token；不悄悄切内容版本。miss合并只能合并bytes生成、等待者各自通过currentguards；等待取消/预算拒绝/LRU/expiry不自动重放业务。内存驱逐仅资源行为，撤权仍每次guard执行。

fixture包括cold/warm/evict/restart/cancel/concurrentmiss/immutablealias/预算，原BOMCRLF/formula/decimalFXamortizationgolden；warm后session/user/org/owner/channel/source/expiry/rawhash/protocol错误全部拒绝，full中途token变化中断。重测175同尺寸/chunks与新cachewarm路径，但仍有rawhash/decode全量工作，不能宣每请求只剩O(chunk)。

## 3. 仅候选org/control投影减量，保原clock和enqueue事务（OPT11）

175首次1000入队5001SQL，约0.77–0.83s；1500有限种子第二轮500/2501SQL约0.383s，第三0/1SQL，零重复，不证明持续新到达无饥饿。singleton只有一组织，三时区不是三组织。

首候选SQL已经有s.org_id及lateralcontrol_version，SELECT追加两列并用scheduler私有candidate/scanner，避免再按条查询org/control。保共享subscriptionColumns/scanner、原候选排序/LIMIT1001截1000、forward/catchup窗口、原每条subscriptionDate(clock_timestamp)位置次数、每job独立Begin/Enqueue/Commit、worker事务currentcontrol/revision/hash/fence和dedup全部不改。

须披露control观察时点从逐项预读提前到首projection；并发resume/restore可能使旧control入队，但worker原currentguard必须skip，后续scheduler发现新control。不能宣并发队列记录与旧实现逐字等价。如要求逐项时点等价，则该往返不能移除。单clock或按时区batchclock会改变午夜语义，本批不做。

fixture覆盖175同有限规模与时区、首查后pause/archive/revision/resume/restore、旧controlskip新control后续发现、重复payload/fence/rollback安全。理论SQL5001→4001、2501→2001、空1→1只是待测门槛，不按比例承诺wall收益。无pool/worker/lease/default/migration变化。

## 4. 生产PG参数保持，正常持久性只做已测范围（OPT13）

实际PG18.6、80连接、128MBshared_buffers、pool10/1/statement15s、三项durability均保持；正常restart11bytecommit/rollbacksentinel通过、所属PID已停止。仅探针，不是业务恢复/OS冷缓存/断电/灾备。没有需调大参数的统计证据，本批不改任何PG/连接池/worker参数。

## 下一完整批次规则

如实施176，先重新盘点全部34OPT/23GAP/TODO，完整source/调用方/fixture/测量工具齐后封存，再统一测试与对比175基线，收齐失败集中修复。不得边改模块边测边发版。应用API/schema137不变则四端复用当前消费者但须精确输入证明；新nativeartifact与目标安装必须单列。当前noTLS/HTTPS/CA、noexistingmodechange、noDocker/WSL/VM/emulator、8Skillsdraft/23formalopen/AndroidJSAPKdeferred/真实外部规则验收均不变，不猜CF域名。
