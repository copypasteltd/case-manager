# 174导航与未来证据：有限使用与本地验证

六任务已封存并本地验证，精确结果见[验证页](<../quality/174-batch-functional-verification.md>)及[最终回执](<../quality/evidence/batch-round-174/174-final-verification.json>)。**本页不是target安装或正式验收声明。** 有限CLI已直接读取实现核对，下面仅给调用语法，不在本次文档交付中执行。范围以[174计划](<../development/174-batch-code-plan.json#L863-L951>)、[开发合同](<../development/174-batch-functional-closure.md>)及[共享源码](<../../app/packages/contracts/src/list-navigation.ts>)为准。

## 先认清运行对象

当前target仍是172：r-d941ed5727b0809c57dffe50／local-server-172／schema137，operation 128ef452b2154df5854608b329e819b4 committed、无pending，依据[172原回执](<../quality/evidence/batch-round-172/172-final-verification.json#L858-L895>)，不是本文新探测。

173独立source／artifact r-c04af28c665ade8715417b65已verified、未安装；[173回执](<../quality/evidence/batch-round-173/173-final-verification.json#L277-L293>)不是173unit／工具已上target的证明。174本地fresh五组件产物r-b60f2f92b885f09d4d382efd／schema137／887files已[独立native Linux验包通过](<../quality/evidence/batch-round-174/174-independent-inspection.json>)，deployed=false。本文不安装173／174，不猜target工具路径或安装位置，不改变服务、既有path modes、TLS、schema或API。

## 项目／申请列表有限导航

| 行为 | 合同要求 | 不表示 |
| --- | --- | --- |
| 声明shared-mobile入口打开目标 | canonical route，等待Promise；throw／reject固定安全反馈 | 全站直接调用已覆盖；任意error可回显 |
| pending重复点同目标 | 抑制重复，settled后显式retry | 自动重放导航或业务命令 |
| hide后旧调用失败 | 不恢复旧error | 目标业务已完成 |
| 改项目／申请state | 白名单state进URL，控件／query key同步，清分页 | q／名称／标题可一起分享 |
| Web后退／前进或mobile进入 | 采用合法state，异常参数default | 从history恢复旧业务记录或权限 |
| 详情返回 | 同活会话数字位置；fresh /me＋list后定位 | 旧records／amount／title缓存或旧cursor续页 |

仅projects／requests：项目state为：空、draft、active、on_hold、closing、archived、cancelled；申请state为：空、draft、in_review、approved、returned、rejected、withdrawn。未知字段、重复state、跨scope值和超长query不采纳；以[codec白名单](<../../app/packages/contracts/src/list-navigation.ts#L1-L20>)为准，不手加业务内容。

### 隐私与返回

1. q、姓名／名称、标题、金额、人员、正文、表单、凭据、opaque cursor、records、authority永不navpersist，不进URL／history payload／持久storage；敏感搜索仅活页RAM，不随返回保存。
2. [返回metadata](<../../app/packages/contracts/src/list-navigation.ts#L21-L46>)只有kind、state、depth、scroll；depth1..5、scroll0..100000安全整数。仅RAM绑定owner string，不是权限snapshot或持久会话恢复。
3. logout、owner／身份切换及现有App失效边界清空；mobile hide清业务数据。deep link缺同活会话metadata时默认位置。
4. 返回必须fresh读/me与list；失败／当前无权不回填旧records、amount／title、authority或cursor，不以旧metadata授权。
5. Android adapter有源码／AST consumer检查，不是Android新JS／APK、正式平台或真机验收。

[实际browser回执](<../quality/evidence/batch-round-174/174-synthetic-browser-verification.json>)与[返回／拒绝回执](<../quality/evidence/batch-round-174/174-synthetic-browser-return-verification.json>)仅为隔离loopback synthetic：active→draft同步URL／select、20→40、详情安全拒绝页的active backlink返回、fresh /me／list顺序及拒绝时旧行隐藏。因real pointer API报no quads，使用guarded observed DOM scripts，不包装为原生点击或production。最初async rAF script timeout后snapshot仍list，未盲重放；后续返回取证独立保留。五图不证明exact native scroll、Android新JS／APK或业务正式验收；两个owned session及loopback servers均已关闭，非owned daemon不动。

## 未来内容工具：显式opt-in与有限CLI

仅increment>=175且显式future opt-in的attempt使用独立producer。174及旧attempt保留原ZIP流程，不重写旧ZIP／receipt／freeze／APK／tag。[实际synthetic CLI](<../quality/evidence/batch-round-174/174-content-CLI-synthetic.json>)已验证五文件seal／verify／restore raw bytes exact及已有目标拒绝；synthetic175不是真实175应用attempt。

1. 人工选未来increment／attempt、全量source、plan／runner及其hash；store在checkout外，无opt-in或增量不足则拒绝。
2. seal按原字节SHA256保存／核对objects，独占完整manifest，最后发布manifest；dedup不等于继承上次清单，缺席路径不从parent补回。
3. verify核对固定manifest hash、路径／size／object hash及source digest；missing／tamper／drift不是verified。
4. restore先验证全部objects，只写checkout外不存在的新目录；不覆盖既有目录／checkout／旧证据，不执行恢复内容。
5. traversal、drive／UNC／ADS、symlink／junction、Windows case冲突、超count／bytes拒绝；中断不发成功manifest，unknown effects先保留未知、不盲目重放。

无parent inheritance／GC／自动migration／远端上传；历史ZIP定位与future object store完整性是不同事实。

<a id="future-cli"></a>
### CLI语法（仅说明，未在本文执行）

按[实现parser及入口](<../../app/scripts/future_attempt.py#L378-L420>)，从checkout根目录使用本机原生Python；大写占位必须替换为人工核对的本地输入，不是安装路径：

```text
python -B app/scripts/future_attempt.py seal --store STORE --increment N --attempt ATTEMPT --future-opt-in --source-root SOURCE_ROOT --plan PLAN_REL --plan-sha256 PLAN_SHA256 --runner RUNNER_REL --runner-sha256 RUNNER_SHA256 [--source-files REL ...]
python -B app/scripts/future_attempt.py verify --store STORE --increment N --attempt ATTEMPT --manifest-sha256 MANIFEST_SHA256
python -B app/scripts/future_attempt.py restore --store STORE --increment N --attempt ATTEMPT --manifest-sha256 MANIFEST_SHA256 --target NEW_TARGET
```

N为175..999999999；ATTEMPT仅小写字母／数字起始，随后小写字母／数字／连字符，总长1..48。STORE必须checkout外且与SOURCE_ROOT无祖先重叠；NEW_TARGET也须checkout外、不存在且与STORE无重叠。PLAN_REL／RUNNER_REL是POSIX相对路径且必须在完整allowlist中，三个SHA为固定64位小写hex。省略可选source-files时仅采用已pin plan的完整source_files，不扫描补齐。seal只在该次显式opt-in后创建新attempt；claim／partial不能覆写或盲重放。verify／restore固定seal返回的manifest hash；restore不执行任何恢复内容。

## 显式本地history：读事实，不推广状态

- 只选明确本地source；每fact带source SHA256和JSON Pointer，hash／pointer drift拒绝。JSON或Markdown仅stdout，不写source、不接current-state自动晋升。
- freeze、packaging increment、business increment、schema、APK、first failure、fresh／reused／deferred分别展示；冲突并列、旧失败保留、cache不fresh。
- 缺本地file／tag object仅unavailable_local／本地未知；不fetch／push、不探remote、不写远端不存在。
- 输出是已选source索引，不是完整历史覆盖、当前部署或正式验收。[实际五source声明](<../quality/evidence/batch-round-174/174-history-request-repair1.json>)、[JSON](<../quality/evidence/batch-round-174/174-history-index.json>)／[Markdown](<../quality/evidence/batch-round-174/174-history-index.md>)和[前后SHA验证](<../quality/evidence/batch-round-174/174-history-CLI-verification.json>)已保留；缺失source声明是synthetic local未知，不推remote。首个request含保留local路径而path_not_public，[拒绝回执](<../quality/evidence/batch-round-174/174-history-CLI-request-refusal.json>)不覆盖，只更正为new request。

按[history parser](<../../app/scripts/evidence_history.py#L284-L298>)，以下只读stdout语法不自动写文件；需留存时人工选择新observer输出，不覆盖旧证明：

```text
python -B app/scripts/evidence_history.py --root REPO --request PUBLIC_REQUEST_REL --format json
python -B app/scripts/evidence_history.py --root REPO --request PUBLIC_REQUEST_REL --format markdown
```

request格式为format=1及sources数组；每项含path、sha256、facts，每fact含kind、label、pointer，可另给typed equals。kind仅freeze／packagingincrement／businessincrement／schema／APK／failure／fresh／reused／deferred。path及request必须位于[public allowlist](<../../app/scripts/evidence_history.py#L26-L36>)，保留local／private／credentials等路径拒绝；每fact只读pin的SHA及JSON Pointer，不查询Git、remote或target。

## 保留界线

本docs-only交付不碰README／AGENTS／app／plan/state/raw，不运行tests／compile／format／build／network／SSH／vault。23正式包open、8Skills draft、外部及业务正式验收open、Android新JS／APK deferred；noTLS／HTTPS／CA、noexisting mode／permission改变、无PG／pool调大；禁止Docker／WSL／VM／emulator。参见[实际验证及未覆盖范围](<../quality/174-batch-functional-verification.md>)。
