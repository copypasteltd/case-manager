# 增量169：受控 Skill 产物晋级与首次安装路径

## 状态与范围

代码与合成回归夹具已经编写，**本文件不代表检查已运行或公司评估通过**。全批来源封存后由主线统一验证，保留首批失败并集中修复。所有八项仓库 Skill 清单保持 `draft`；本轮没有生成公司批准文件、实际签名、真实模型结果或生产 published 包。

本项修复的是首次可执行产物的生产者，不是放宽现有运行时或数据库发布台账。原安装器要求包为 published，原运行器默认拒绝 draft／tested／pilot；数据库发布台账无记录时兼容已安装配置，故“台账 published 要求成功运行”本身不构成逻辑闭锁。缺口是当前构建器只原样复制 draft，缺少受控评估／批准资料到精确可安装产物的仓库内路径。

## 实现文件与消费链

- [晋级及核验模块](../../app/agent-runtime/src/skill-release.ts)：`describe`／`promote`／`inspect`，无 HTTP 接口、无数据库写入、无模型调用。
- [晋级回归夹具](../../app/agent-runtime/src/skill-release.test.ts)：临时 Ed25519 密钥及明确 synthetic 资料，只证明签名、摘要、分级、来源、门禁等代码；不能作为真实模型评测。
- [运行器打包器](../../app/scripts/build_native_runtime_release.py)：可显式选择经过核验的 published 候选；未提供候选仍保持原全 draft 打包语义。
- [打包夹具](../../app/scripts/skill_release_packaging_test.py)：信任输入、非published拒绝、当前可信核验器、秘密环境隔离与准确覆盖。
- 原 [安装入口](../../app/backend/internal/deployment/provision.go) 和 [静态配置描述器](../../app/agent-runtime/src/describe-profile.ts) 仍只接受 published，原 [正式运行门禁](../../app/agent-runtime/src/skills.ts) 和 [SDK消费者](../../app/agent-runtime/src/codex-adapter.ts) 不变。
- 原 [Web台账](../../app/web/src/AgentRuntime.tsx) 与 [共享移动台账](../../app/mobile/src/pages/secretary/runtime.tsx)（Android／微信／抖音）仍负责已安装精确配置的查阅、本人成功运行、外部评测登记、发布／停用；不在普通客户端增加公司签名私钥或任意安装接口。

无新增迁移，不更改业务工具、catalog/controller、OpenAPI或历史证明。

## 两层发布与 bootstrap

1. 开发源码仍 draft。审阅准确源码、SDK、工具、配置和技术限制，由独立公司流程准备评测集、结果、原生隔离、模型契约及业务签批资料。
2. 部署命令严格按 `draft → tested → pilot → published` 生成**三个不同的新目录**。不能跳级；后一级签名固定前一目录回执 SHA-256，来源或配置改变必须从新 tested 重新开始。
3. tested 可引用真实的受控代码评定；pilot 和 published 必须由有权签署人明确声明独立真实模型评定 `kind:real_model`。三阶段均要求通过数大于0、失败／跳过为0；所有资料文件实际存在且完整 SHA-256 一致。未完成评估的失败／跳过应继续保留在外部资料或已有应用台账，不通过晋级命令伪装。
4. tested／pilot 只是可审阅的治理产物，**不能通过普通执行器运行**。本命令不新增在线 pilot 后门，也不提供任意shell／HTTP／DB绕过。首包真实模型评估由明确批准的独立公司流程提供；其是否真实、充分及被公司接受仍是外部事实，不由一次摘要核对推导。
5. 完整 published 候选可经显式打包输入进入运行器。随后执行原部署身份安装命令，再以本人准确配置实际完成运行，使用原四端台账登记发布决定；两层证据都保留。

## 信任、输入与不变性

### 独立信任策略

由公司批准的仓库外普通 JSON 文件，完整文件 SHA-256 从独立可信渠道固定，不能与候选一起下载后自动信任。工具不生成或保管公司私钥。策略结构：

```json
{
  "schema_version": 1,
  "organization_id": "<真实组织UUID>",
  "approvers": [{
    "key_id": "<公司登记的公钥编号>",
    "actor_id": "<真实批准人UUID>",
    "public_key_spki_base64": "<Ed25519公钥SPKI DER的Base64>",
    "stages": ["tested", "pilot", "published"]
  }]
}
```

组织、批准人和公钥编号均必须匹配。策略本身的授权由部署经办人／公司签批核对，不因写入 UUID 就证明该人是当前组织成员。吊销或改信任策略后旧链不自动搬到新策略；需要重新审批。

### 每阶段私有输入

绝对路径普通 JSON，Linux权限0600，最大64KiB；拒绝未知字段。字段定义为 [PromotionInput](../../app/agent-runtime/src/skill-release.ts)：

- `skill_id`、`stage`。
- `inspection:{skill_id,profile_id,model,working_directory,mcp_endpoint,api_base_url?}`，与目标安装和原生broker一致。`profile_id`有效UUID；模型及endpoint仍走原静态描述器严格校验。
- `approval:{organization_id,actor_id,key_id,approved_at,reference,reason}`；UTC时间精确到秒，不能未来超出五分钟，不得倒退前级批准时间。引用及原因1–200字符。
- `evaluation:{kind,set_version,set_sha256,results_sha256,reference,passed,failed,skipped}`；真实外部资料与本地合成验证分别标明。
- `evidence:{dataset,results,native_isolation,model_contract,business_approval}`；每项为 `{path,sha256}`，绝对非链接普通文件，1字节至32MiB。数据集／结果摘要与evaluation一致。文件只读取和核对完整摘要，不执行内容、不把其中指令当命令。

### 精确签名与目录

`describe`输出按键名排序、UTF-8、单行且带一个换行的 canonical JSON statement，**未签名、未批准**。statement包含全部准确源和候选Skill摘要、SDK/配置摘要、工具和限制、评测/批准/各证据摘要、信任策略摘要及父回执摘要。公司授权签署人以独立Ed25519私钥对该**完整原字节**签名，提交：

```json
{
  "statement": {"...": "describe输出的完整JSON对象，不得删改"},
  "signature_base64": "<64字节Ed25519签名的标准Base64>"
}
```

工具不提供自动签署命令，不能把工具生成或测试密钥当公司批准。`promote`重新读取原资料、描述配置、计算源码与候选摘要，验证确切statement与可信签名；再次核对当前源码后独占创建新目录。已存在目录拒绝，不覆盖、不重用；成功文件0444、目录0555。权限不能阻止root/文件所有者事后修改，所以后续每次消费仍需外部回执摘要＋签名＋全文件核验，不能只信只读标志。

产物只包含该Skill的原schema／指令／引用、晋级manifest、原draft manifest、逐文件清单及完整三阶段签名链。私有数据集、结果原文、证据路径、提供商／数据库秘密和签名私钥不复制进包。目录中额外文件、链接、深度超限、内容变化、断链、换Skill/SDK/配置/组织均拒绝。

## 精确CLI

以下是待真实资料齐备后由经办人执行的命令模板，尖括号均是缺失的外部事实，不是可用凭据。本轮不运行这些命令。编译只在全批封存后的统一验证阶段进行。环境使用原生Node22.15至22.x，工作区现有依赖，不运行容器／模拟器。

```text
node app/agent-runtime/dist/skill-release.js describe --repository <绝对仓库根> --input <绝对tested-input.json> --trust-policy <仓库外公司策略.json> --trust-sha256 <完整策略SHA256> --output <不存在的绝对tested-statement.json>

node app/agent-runtime/dist/skill-release.js promote --repository <绝对仓库根> --input <同一tested-input.json> --trust-policy <公司策略.json> --trust-sha256 <策略SHA256> --approval <私有tested-approval.json> --output <不存在的绝对tested目录>
```

取得公司签批的pilot真实评估输入后，以 `--parent <tested目录> --parent-sha256 <tested回执SHA256>` 调用同一describe/promote。published同理固定pilot目录及回执。输出的 `receipt_sha256` 是该目录release.json完整摘要；下一阶段及打包必须从独立批准清单核对，不自动从候选信任新摘要。

```text
node app/agent-runtime/dist/skill-release.js inspect --repository <绝对仓库根> --candidate <published目录> --candidate-sha256 <独立固定回执SHA256> --trust-policy <公司策略.json> --trust-sha256 <策略SHA256>

python app/scripts/build_native_runtime_release.py --output <新运行器目录> --skill-release <published绝对目录> --skill-release-sha256 <独立固定回执SHA256> --skill-trust-policy <公司策略.json> --skill-trust-sha256 <策略SHA256>
```

每个Skill可重复成对提供`--skill-release`与`--skill-release-sha256`，最多8个且不能重复覆盖同Skill。打包器只运行当前源码编译的可信核验器，不运行候选里的代码；核验子进程不继承提供商／数据库秘密。包内只允许对应manifest由draft变published，全部共同schema和引用必须仍与本次源码精确相同。每份完整公开签名链保存在运行器的skill-releases子目录，并计入发布摘要。

[生产总打包器](../../app/scripts/build_production_release.py)由主线接入同名四个显式参数及来源清单，未提供候选仍调用默认全draft语义。生产总包命令同样可提供 `--skill-release`／`--skill-release-sha256`／`--skill-trust-policy`／`--skill-trust-sha256`；它只消费完整核验的准确published产物，不能从环境变量推测或自动启用。不得在已封装产物内手工替换manifest、改摘要或伪造主包清单。生产参数联动另有mock build夹具，不运行实际编译。

## 部署仍依赖的真实事实

- 公司真实组织／批准人／公钥策略、独立策略SHA、逐Skill真实脱敏评测集、实际模型结果及业务签批。
- 精确Codex SDK/CLI、模型合法资格和目标端点，目标Linux systemd/cgroup隔离验收；此命令不证明隔离已经成立。
- 目标Node/CLI/broker/release pins、原始配置profile ID、MCP/private relay地址、模型与工作目录，和安装器所需独立迁移身份、普通升级至当前schema。
- 首次profile安装以后，本人实际成功运行、近期MFA及现有四端正式台账决定仍需单独完成。

缺少上述真实资料应明确保持未发布／未安装。GAP-09/10/11/12/13/15/16/18/19/23/26/28的正式验收未因这一代码波次关闭，真机、网络性能／实网120GB、历史迁移／容灾和AI费用控制不重新引入范围。

## 待统一验证

已写回归包括：正常三阶段、draft源码字节保持、tested/pilot不能普通执行、跳级/换Skill/换配置/换组织/时序错误、失败/跳过/缺证据、信任不匹配、伪造签名、来源/公用schema漂移、额外文件/篡改、不可覆盖目录、链接输入，以及packager秘密环境隔离/只覆盖manifest/保留公开链。实际结果待主线封存后统一收集；这里不先填通过数量。
