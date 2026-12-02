# 176：整批优化验证与准确来源

本轮四任务全部source/consumer/fixture/tool先齐，再封存initial/repair1各2999份源码统一验证。初轮失败与定向复验分开，准确比较见[对比回执](<evidence/batch-round-176/176-measurement-comparison-final-covered.json>)。

## 结果分层

| 来源 | 实际结果 |
| --- | --- |
| [initial seal](<evidence/batch-round-176/freeze-code-initial.json>) | 2999文件；source b96f157c9a2e9e0b174a8f6daeb99eaada2933127cc6ef450c46d4539a9f9afe |
| [工具首轮](<evidence/batch-round-176/release-initial.json>) | release108发现/104pass/4Linux-only skip；bootstrap55、manifest21、future20、history17、175collector13、176collector29、PGCI20、state24、static10、components13、wave7通过 |
| [原生initial](<evidence/batch-round-176/native-initial.json>) | 170pass/2fail/0skip；170条测量和18组benchmark完成，original overall false保留 |
| [初轮发现](<evidence/batch-round-176/176-initial-findings.json>) | 新未知scope损坏fixture误用未安装扩展digest函数；helper绑定父testing.T导致父Goexit。迁移已有原生sha256，无需安装扩展 |
| [repair1 seal](<evidence/batch-round-176/freeze-code-repair1.json>) | 2999文件；source 883395e4d1efcdb0ccd568540c2c420af1560bab2b521bae82960ce207ba451b；只修改新增导出fixture一文件，生产与benchmark代码不变 |
| [定向复验](<evidence/batch-round-176/native-repair1.json>)／[日志](<evidence/batch-round-176/native-repair1-affected-test.log>) | 导出warm guard 10pass/0fail/skip，新隔离PG已停止；未重跑其它业务或基准 |
| [latest coverage](<evidence/batch-round-176/native-final-covered.json>) | 164条未受影响initial通过+10条fresh受影响复验=174pass coverage；**非174条完整重跑**。170测量/18基准仍original execution |

## 功能与测量

- 文件当前页20/100/first/next、company/same-multi-project/trashed/viewer/archive/head/hold均比原detail/seed oracle；empty、missing、duplicate、错误/changedbasis整页failclosed。实际非空页2次SQL，空页1次。公司100页561→2、项目661→2；3次合成wall中位分别78.60→18.15ms、94.20→22.18ms，不是线上p95。
- CSV独立1332-byte BOM/CRLF/formula/decimal golden、范围尾块、cache复制别名、容量/LRU/TTL/新Service、inflight/waiter/busy/cancel/singleflight、token mismatch、render/raw/protocol/scope/expiry均执行。真实HTTP/PGwarm后owner/channel/versions/session/source/expiry/rawhash/原token拒绝通过。Full周期重新认证/Validate源码已接通，但未单独执行真实慢速HTTP中途撤销。
- 1/8/16MiB Cold/Warm Full/64/512KiB共18组基准，1xwall和累计分配不是CPU/p95/RSS。16MiB64KiB由256次render减为cold1/warm0：56.42s→35.30/35.70s，20632.38MiB→10325.86/10309.46MiB。512KiB32次→1/0：7.126s→4.613/4.463s，2579.06MiB→1319.09/1302.69MiB。完整cold216.11ms较基线196.48ms更慢，warm157.50ms；不隐藏不利结果。
- 当前CSV每段仍完整rawhash/decode，因此不是O(chunk)。基准新旧校验oracle及输出copy有不同固定开销，纯比较不含PG权限/网络，不外推生产延迟。
- Scheduler999/1000/1001/1500 singleton三时区：1000首次5001→4001 SQL，1500第二轮2501→2001；去重/窗口/有限尾进相同。保每item DBclock与perjob事务；5种stale配置/暂停/归档/resume/restore、fence、dedup错输入与rollback都执行。不宣多组织或持续新到达公平性。

## 持久性、资源与回顾

Initial正常commit/rollback11-byte探针stop/start通过；initial和repair1所属cluster均已停止、目录保留。PG18.6/80 connections/128MB/三项durabilityon，pool10/1/15s不提高。正常探针不是业务恢复、断电或灾备。原始[selected日志](<evidence/batch-round-176/native-initial-selected-tests.log>)和[18组CSV日志](<evidence/batch-round-176/native-initial-csv-benchmark.log>)保hash；[focused review](<evidence/batch-round-176/176-focused-cache-review.json>)只读未发现确定缺陷，不替代执行。

## 构建与尚未安装

Initial五组件fresh build及[独立验包](<evidence/batch-round-176/176-independent-inspection-initial.json>)通过；fixture修复后最终五组件再次fresh构建，[最终独立验包](<evidence/batch-round-176/176-independent-inspection-repair1.json>)通过。最终release为r-1ea6be6aa50d571ed50df482／887文件／schema137，manifest 1ea6be6aa50d571ed50df4821d72ce8a7518b62b2125d53ff87fd6c4e15e3934，archive SHA c60721852bb96924c53e21486c2ae37b8a56e5b6cb3a0c33689def907ac63f38；[准确最终回执](<evidence/batch-round-176/176-final-verification.json>)固定最终源码与产物，不把initial改名。当前目标仍172，173未来unit未安装。Web/mobile/contracts/runtime/Skills/deploy输入未改：174业务结果按输入复用，不冒新业务执行，Web/runtime编译与服务包构建另有fresh命令记录。

schema137、23formalopen/8draft、Android新JS/APK/真实公司/云/模型/TG/平台/业务验收仍开放；noTLS/HTTPS/CA、noexistingmodechange、noDocker/WSL/VM/emulator。部署及正式验收不由本轮测试或构建推得。
