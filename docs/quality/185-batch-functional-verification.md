# 185只读测试影响计划验证与来源

先完成全部185 planner／Wave调用方／测试／collector source consumers／台账工具，保存整批raw source，再统一运行完整27组portable工具检查与独立实际CLI probe。收齐首次失败后集中修复、再封存、只跑受影响检查。

| 边界 | 本轮要验证 | 不能外推 |
| --- | --- | --- |
| 输入身份 | 两份元数据SHA、重复键、路径／摘要、完整当前after范围、added／modified／deleted准确 | 不验源码ZIP、不证明原生产物或上游历史真实性 |
| 影响目录 | Web／移动／shared／runtime／backend／deploy／未知／删除／full及无变更，确定性与reason | 不是完整import图、逐业务用例实际发现 |
| 执行分层 | selected义务、not-run、Android延期、systemd未实现runner、Linux5准确ID | 计划不是执行，不自动复用失败／skip／同键结果 |
| 实际CLI | 普通入口不带-B读取固定封存、坏pin拒绝、完整currentafter验证、目录／缓存前后hash不变 | 没运行所列测试或启动服务 |
| 历史保持 | 当前181／183服务器包／184Web包与封存／旧失败都不改 | 不把工具测试通过转成部署或业务验收 |

## 实际结果与集中修复

initial与repair1均3060份源码，先齐后封存。初始27工具组588发现，其中新增impact组47用例有3条失败，其他26组通过且4条Linux-only跳过；首个实际CLI探针读184封存元数据返回2，未生成计划。失败与原始来源保留。

独立只读诊断确认Windows路径lstat与句柄fstat在同一文件上的ctime不同，但各自before／after稳定、birthtime一致。限定源码复核确认直接比较跨API完整identity为根因，不是坏pin／源码变更。集中repair1仅修改planner及其用例：Windows跨API用共同device／inode／mode／size／mtime／attributes加必需birthtime，各API自己的完整identity仍前后相等；POSIX完整比较、regular／reparse／size／raw SHA等约束全部保留，不通过删ctime或放宽路径校验修复。

repair1影响组49条全部通过，其他26组保留首轮，最新覆盖590＝586pass＋4skip，**不是全590一次新执行**；Windows4skip不算native proof。8项实际CLI探针通过：真实184六客户端文件、185完整当前来源、坏pin拒绝、同源affected零义务／full全义务、合成shared四端、deleted全选、unknown全选。普通Python入口不带-B，应用scripts及缓存目录、探针输入目录前后hash不变，源封存保持一致。

每个成功stdout的plan_sha256独立重算，19目录项均not_run／not_assessed／automatic_reuse=false。7份plan只是输出样本，不是所列测试的执行结果；periodic full不创建调度，Linux5准确ID仍需真正原生发现／无skip通过，systemd现场／AndroidJS构建仍单独延期。

CLI probe使用隔离合成snapshot证明sharedcontract四端／delete未知全选，另用真实184initial→repair1 6个客户端文件与185完整来源。不得改写这些历史freeze／ZIP／失败。应用backend／Web／mobile／packages／runtime／Skills／deploy与184准确封存逐字节相同，不重新执行旧业务用例或构建，也不将184两个小程序600秒超时或vault锁定未SSH改为通过。

最终台账／Wave／collector消费者另实际执行46条全pass、0skip；source ZIP逐成员与digest、当前投影、历史来源、准确产物身份和新文档链接检查通过。未新建浏览器、服务或后台守护进程。

[最终完整性](<evidence/batch-round-185/185-final-source-and-delivery-checks.json>) · [最终来源](<evidence/batch-round-185/185-final-verification.json>) · [首轮工具](<evidence/batch-round-185/release-initial.json>) · [影响组复验](<evidence/batch-round-185/release-repair1.json>) · [真实CLI](<evidence/batch-round-185/185-readonly-cli-probes-repair1.json>) · [首个CLI拒绝](<evidence/batch-round-185/185-initial-readonly-probe-refusal.json>) · [元数据诊断](<evidence/batch-round-185/185-readonly-file-identity-initial-diagnostic.json>) · [集中修复范围](<evidence/batch-round-185/185-central-repair1-scope.json>)。
