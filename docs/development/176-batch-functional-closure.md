# 176：有测量依据的代码减量（已实现与验证，未部署）

本轮按[四任务声明](<176-batch-code-plan.json>)完成34OPT/23GAP/TODO盘点、全部生产实现、HTTP调用方、用例和测量工具后，封存initial/repair1各2999份源码，再统一验证。依据[175基线](<../quality/evidence/batch-round-175/175-final-verification.json>)，实际比较见[176来源固定对比](<../quality/evidence/batch-round-176/176-measurement-comparison-final-covered.json>)。

## 已实现范围

1. **文件当前页集合投影**：[列表调用](<../../app/backend/internal/files/files.go>)在原裁切/cursor之后调用[有界集合投影](<../../app/backend/internal/files/file_projection.go>)；主listSQL、祖先过滤、排序、分页、详情presentFile与mutation保留原样。<=100行，一次同池statement；行basis变化、缺失/重复、SQL/scan/rowsErr整页拒绝，不发布部分能力。LegalHold保留原flag，有效retention hold单独决定trash gate。无跨请求授权cache。
2. **不可变CSV字节复用**：[私有cache](<../../app/backend/internal/finance/report_content_cache.go>)仅保存已完整校验的bytes，不存Actor/session/权限。每请求保留owner/current session/user-org版本、report/source权限、DBexpiry、rawJSONhash/decode/protocol/scope。[range服务](<../../app/backend/internal/finance/report_csv.go>)只复制<=512KiB范围，full返回独立copy；HTTP周期重新认证并校验初始内容token，不切换内容版本。
3. **调度候选投影**：[scheduler](<../../app/backend/internal/finance/subscription_jobs.go>)首查询同时输出org/control，移除逐项重查；每item原DB clock、forward/catchup、每job独立事务、dedup和worker current revision/hash/control/fence保持。control观察时点提前；并发resume/restore的旧payload由worker skip，后续调度发现新control，不宣并发队列记录逐字等价。
4. **准确测量工具**：[176 runner](<../../app/scripts/performance_measurement176.py>)严格绑定producer文件/test/package/marker，四包必须有真实结果。175 producer在176源码上重跑与原175执行分别标记；cache的20字段与18组基准固定白名单。

## 实际收益及不利结果

| 路径 | 175基线 | 176实际 | 限制 |
| --- | ---: | ---: | --- |
| 公司100条文件页 | 561次SQL；中位78.60ms | 2次SQL；中位18.15ms | 混hold/head、3次合成重复，不是线上p95 |
| 同项目100条文件页 | 661次SQL；中位94.20ms | 2次SQL；中位22.18ms | 同原detail/seed oracle，无授权缓存 |
| 1000订阅首次 | 5001次SQL；833.73ms | 4001次SQL；666.95ms | 单组织有限种子，3时区不是多组织公平性 |
| 1500种子第二轮500条 | 2501次SQL；383.22ms | 2001次SQL；353.34ms | 保dedup、窗口及worker安全，非持续新到达证明 |
| 16MiB/64KiB分块完整下载 | 256次render；56.42s／20632.38MiB累计分配 | cold1次render，35.30s／10325.86MiB；warm0次，35.70s／10309.46MiB | 1x纯基准wall/累计分配，仍每段全JSONhash/decode，不是O(chunk) |
| 16MiB/512KiB分块 | 32次render；7.126s／2579.06MiB | cold1次，4.613s／1319.09MiB；warm0次，4.463s／1302.69MiB | 不含网络或PG权限耗时，不是CPU或峰值RSS |
| 16MiB full | 196.48ms／80.60MiB | cold216.11ms／72.60MiB；warm157.50ms／56.21MiB | **cold本次更慢**，不宣所有路径加速 |

## 验证与失败时序

工具首轮12组全部通过；原生initial为170pass/2fail/0skip，170条测量和18组benchmark完成。失败是新scope损坏fixture误用未安装pgcrypto的digest函数，和父测试helper的失败归属；不是生产guard被绕过。全部首轮结果收齐后仅修该fixture，repair1重新封存，定向10条通过。[覆盖回执](<../quality/evidence/batch-round-176/native-final-covered.json>)保留164条未受影响结果+10条fresh复验=174条latest coverage，**不是174条整批重跑**；原false回执不改。

原生初轮与复验所属PG均已停止、目录保留；正常提交/回滚11-byte探针只在initial执行，不外推业务恢复或灾备。[完整验证说明](<../quality/176-batch-functional-verification.md>)分列构建、独立验包及复用来源。

## 当前边界

schema137及旧迁移/receipt/ZIP/tag不变。Web/WeChat/Douyin/Android和Runtime/Skills源码未改，功能用例复用准确旧输入，不冒新业务执行。PG18.6/80连接/128MB、pool10/1/15s保持；noTLS/HTTPS/CA、noexistingmodechange、noDocker/WSL/VM/emulator。当前目标172，本轮优化未安装；173未来unit差异不能自动套用。23formalopen、8draft，Android新JS/APK与真实公司/外部验收保持开放。
