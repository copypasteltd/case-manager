# 181：准确兼容发布与独立只读验证（已执行）

[最终分层回执](<evidence/batch-round-181/181-final-verification.json>)passed=true/deployed=true；当前r-bb05ec0a483ec096175bf0ec/configlocal-server181，888files/schema137。先三任务code/caller/fixture/tool齐，再封存3033源码，统一检查；没有在验证前写为deployed。

## 来源和实际检查

| 证据 | 实际结果 |
| --- | --- |
| [源码封存initial](<evidence/batch-round-181/freeze-code-initial.json>) | 3033source，SHA68d28784ce444424bf643f11da955316860e02c57c2796caabd8878ae88a1b08；应用/四端/runtime/Skills/deploy输入与180字节相同 |
| [Windows工具批次](<evidence/batch-round-181/release-initial.json>) | 21组通过：release108发现/104pass/4Linux-only skip；bootstrap55/manifest33/future20/history17/175collector13/176collector29/assembly17712/owned17711/observer17710/178tool12/179tool13/180tool12/assembly18112/owned18112/observer18115/PGCI20/state32/static10/components13/wave7 |
| [原生Python契约](<evidence/batch-round-181/native-toolcontracts-initial.json>) | exact3033source独立提取并核对，6组suite共80条通过，0fail/error/skip；不调用实际service/DB写入，非180业务重跑 |
| [兼容组装](<evidence/batch-round-181/server-assembly-initial.json>) | 五组件exact180reused、0compiler，四unit取current177准确manifest字节，追加181metadata、888files/schema137；旧180/177包未改 |
| [独立Linux验包](<evidence/batch-round-181/181-independent-inspection-initial.json>) | non-root、manifest/archive/files/schema核对通过，验包不是部署 |
| [fresh只读baseline](<evidence/batch-round-181/181-target-readonly-baseline.json>) | current177/configSHA/75running/DBPID899938/root0777/旧7configfiles，writes=false/new181absent |
| [零写plan](<evidence/batch-round-181/181-deployment-plan-initial.json>) | SHA6dc9d215f109480263b18d2966e1eff0353ee7cc2cee685965510223e82ffb43；no lock/gate/config/write，noDBrestart/migrate/unit-site-tool-replacement/TLS，observation=false |
| [单次激活](<evidence/batch-round-181/181-activation-initial.json>) | 操作bb4daf7aac674206ab0bb67a3eaf7a3bcommitted，配置local-server181/SHA05f385dc23c88fc887f30e99a4286a0774f306ed6d99a3e200892a66cc9a3df1；只stop/start四ordinary，不重启DB |
| [独立后验](<evidence/batch-round-181/181-deployment-verification-initial.json>)／[只读复观测](<evidence/batch-round-181/181-deployment-readonly-reobservation.json>) | committed/no pending/gate/pointersmatch，75原运行service保留/DBPID未变，旧metadata/config/tool/site/unit、HTTP/gzip/schema/roles/defaults与observationoff均通过 |

## 约束用例与准确scope

组装用例覆盖错误180/177pin、wrong172 legacy即使unit相同仍拒、非canonicalJSON、source drift、单位字节/组件input/output不同、不能编译/覆写旧包。Deploy用例验证plan不写/不lock，原schema及config/unit/site/tool绑定，锁前/内plan漂移拒绝，partial/unknown不重试/不cleanup、7配置只有API两identity变化；观测true/invalid/duplicatefalse/empty/space拒绝。只读observer独立解析allenv，保留absent/exactfalse而不依赖notification日志推导启用。

service集合测试75/76及空/duplicate/bounds拒绝，实际后验保完整baseline集合而非只比数量。DBPID899938和旧config目录、7文件、unit、site、tool模式/owner/xattr前后比对。原root0777与现有路径权限原样，不因path验证而chmod。

static原/gzip摘要、解压、Vary和旧site max-age31536000核对，不要求原来没有的immutable指令。PG inet127.0.0.1/32只按精确hostmask规范，拒宽网段；app/migrator均非提升角色、schema137名称hash、loopback18432/SSLoff、80/128MB/durability3on保持。HTTPWeb/anonymousAPI200/no-store，internal /health/ready正确，publichealth404；新请求日志identity正确且不含rawpath/query/body。

## 复用与未完成

180的387selectednative结果、13指标及列表SQL25/105→6是retained，不是181重新执行业务；没有生产业务行或真实公司样本重测。179观测支持已随新binary安装但保持disabled，没有live heartbeat/持续队列/独立告警/送达SLO验收。新兼容包Manifestbb05ec0a483ec096175bf0ecdfc9ae5516ffb44d763a79e7c8771f01969926f2/archive028fbe73b9413477c3dd33750a9adebd12ee285c91e3cea0f46668f8907f1e5a。

本轮未重放激活或执行真实故障rollback，不改旧ZIP/回执/tag/迁移/早先失败；无新截图或完整四端business acceptance。32partial/2pending、23formalopen/8draft、AndroidJSAPK/CFdomain/PG实测收益调参/真实云模型TG平台公司验收继续开放。NoTLS/HTTPS/CA/noexistingmode/noPGpoolworkerincrease/noDockerWSLVMemulator。
