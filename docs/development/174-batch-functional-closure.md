# 174完整批次：有限导航与未来证据（本地验证／未部署）

## 状态与依据

六任务source／consumer／fixture／tool已齐；[initial seal](<../quality/evidence/batch-round-174/freeze-code-initial.json>)与[repair1 seal](<../quality/evidence/batch-round-174/freeze-code-repair1.json>)分别保留2981份source，原ZIP不覆盖。首轮失败收齐后仅集中修复四个tool source／case文件，客户端输入未变。已收实际types／clients／builds、受影响工具、native Linux、runtime及独立验包回执，详见[174验证页](<../quality/174-batch-functional-verification.md>)。[最终汇总](<../quality/evidence/batch-round-174/174-final-verification.json>)已绑定原回执及hash。**本地通过不等于174安装、生产业务或正式验收。**

先读依据：[仓库约定](<../../AGENTS.md>)、[174六任务计划](<174-batch-code-plan.json#L863-L951>)、[原设计](<174-navigation-evidence-wave-design.md>)、[共享导航源码](<../../app/packages/contracts/src/list-navigation.ts>)及[共享fixture源码](<../../app/packages/contracts/test/list-navigation-cases.ts>)。设计标题中的“未实现”保留为原设计状态；实现／验证状态分别以精确源码及实际回执陈述。

## 当前target与历史source分开

| 层次 | 保留事实 | 不能推出 |
| --- | --- | --- |
| 当前target172 | [172回执](<../quality/evidence/batch-round-172/172-final-verification.json#L858-L895>)：release r-d941ed5727b0809c57dffe50、configuration local-server-172、schema137；operation 128ef452b2154df5854608b329e819b4 committed，pending为空 | 173／174已安装 |
| 173独立source/artifact | [173回执](<../quality/evidence/batch-round-173/173-final-verification.json#L222-L293>)：r-c04af28c665ade8715417b65已独立verified、未deployed；未来unit／工具未安装 | 173是当前target；复用172结果算173新执行 |
| 174本地source／artifact | 六任务已seal；fresh五组件产物r-b60f2f92b885f09d4d382efd／schema137／887files，[独立native Linux验包通过](<../quality/evidence/batch-round-174/174-independent-inspection.json>) | 174已部署、全业务验收、34OPT或正式包已关闭 |

[173原观察](<../quality/evidence/batch-round-173/173-final-verification.json#L1-L18>)的DB basis／overall unknown不因部分ready而提升。本文无目标查询、无173unit／工具安装。

## C174-01：Promise-aware shared-mobile导航

- 保留canonical route及目标校验。仅声明的page／UI入口及项目／申请列表直接导航消费结果；不把Web同步BrowserRouter导航伪装成Taro Promise，不冒称其它全站调用已覆盖。
- 同步validation throw、Promise reject均呈现固定安全反馈，不显示任意底层异常、URL或敏感输入。
- 同目标pending抑制重复，settled后允许用户显式retry；hide／失活清旧error，迟到结果不得重新显示旧反馈。
- 导航结果不是业务完成回执，不新增授权、业务命令或自动重放。fixture文本不证明案例已通过。

## C174-02：仅项目／申请列表state URL

[共享codec](<../../app/packages/contracts/src/list-navigation.ts#L1-L20>)只允许projects／requests，默认state为空：

| scope | 白名单state |
| --- | --- |
| projects | 空、draft、active、on_hold、closing、archived、cancelled |
| requests | 空、draft、in_review、approved、returned、rejected、withdrawn |

query仅允许唯一state；未知字段、重复state、跨scope值或超长query回default。当前共享源码上限512字符，编码只输出白名单state。Web POP／forward、shared-mobile进入须同步控件及list query key，state变更清分页；不扩到其它列表。

**q、姓名／名称、标题、金额、人员、正文、表单、凭据、opaque cursor、records、authority永不navpersist**，不进URL、history payload或持久storage。敏感搜索最多留当前活页RAM，不随返回metadata保存。

## C174-03：同一活会话数字返回位置

[返回契约](<../../app/packages/contracts/src/list-navigation.ts#L21-L46>)严格四字段{kind,state,depth,scroll}：kind／state沿用白名单，depth安全整数1..5，scroll安全整数0..100000，额外字段拒绝。

- ListReturnMemory仅RAM；owner string是失效边界，不是授权票据。未绑定不能保存，owner变更／空值、logout／身份切换及现有App缓存失效边界清空；读取防御性副本。
- 详情返回、POP／forward只恢复位置意图。**先fresh读取/me和当前list，再应用有界depth／scroll；不cache或回填旧业务事实。** 刷新失败、身份不符或权限变化时不恢复旧records、amount／title、authority或cursor。
- mobile hide仍清空业务数据，返回metadata与业务缓存分离。deep link无同会话metadata时安全default，不制造历史或权限。
- shared-mobile／Android ScrollView adapter是源码consumer，不是新Android JS／APK或真机验收。

## C174-04：仅未来增量显式opt-in的内容对象证据

独立[future producer](<../../app/scripts/future_attempt.py#L267-L420>)仅对increment>=175且显式future opt-in可用，不替换174及更早原ZIP producer。[实际synthetic CLI](<../quality/evidence/batch-round-174/174-content-CLI-synthetic.json>)已seal／verify／restore五文件且原字节exact，已有target拒绝；这是synthetic175，不是真实175应用attempt。有限[CLI语法](<../operations/12-navigation-evidence174.md#future-cli>)已按源码核对，不代表target已安装。

- 每attempt完整manifest固定increment／attempt、全相对路径／size／原字节SHA256 object hash、显式plan／runner hash，以及现有sorted(path+NUL+sha+NUL) source_sha256。无parent inheritance／GC／旧ZIP migration。
- 去重仅以相同原字节SHA256为据；独占create，已有object复核，manifest最后发布。来源drift／中断不发成功manifest，不把缺失对象当删除完成。
- store和restore目标在checkout外。restore固定manifest hash，先验证全部objects再写不存在的新目录；不覆盖checkout／旧证据，不执行恢复内容。
- 拒绝traversal、drive／UNC／ADS、symlink／junction、Windows大小写冲突及超count／bytes；CRLF／BOM／binary须逐字节保真。
- 169–173原证明、174本轮ZIP、历史receipt、九freeze、旧APK／tags原字节不改；新producer不表示旧attempt已经迁移。

## C174-05：显式本地来源只读history

仅消费明确选定本地source，JSON／Markdown stdout-only；不扫全部旧档、不写证明、不网络查询或push、不由current state自动晋升。

每fact绑定source SHA256＋JSON Pointer；hash／pointer drift拒绝。freeze、packaging increment、business increment、schema、APK、first failure及fresh／reused／deferred分列；冲突并列、旧fail保留、cache不算fresh。缺本地file／tag object为unavailable_local／本地未知，不推远端不存在，不补无来源值。[实际history CLI](<../quality/evidence/batch-round-174/174-history-CLI-verification.json>)消费五个显式source声明，JSON／Markdown输出且输入前后SHA不变；缺本地记录为synthetic未知，不是远端探测。最初request误用保留local路径而拒绝，[原失败](<../quality/evidence/batch-round-174/174-history-CLI-request-refusal.json>)与[更正new request](<../quality/evidence/batch-round-174/174-history-request-repair1.json>)均保留。

## C174-06：consumer／manifest与174状态绑定

[计划](<174-batch-code-plan.json#L933-L951>)声明client／tool manifests、runner、current-state与174输入联动，导航fixture wrappers及native adapter consumer须完整列入。列表存在不等于命令执行。

174plan、source seal与actual receipts显式绑定；不得以173source、172target或旧测试冒充174。[clients initial](<../quality/evidence/batch-round-174/clients-initial.json>)为本轮新执行，repair1不改其输入；[runtime repair1](<../quality/evidence/batch-round-174/runtime-repair1.json>)也是新执行，不冒称复用。fresh／reused／deferred按原回执及hash分列。34OPT／23GAP范围及外部剩余保留[原计划登记](<174-batch-code-plan.json>)；有限OPT15／32与closure不关闭全部优化、不自动减少partial／pending或正式包。

## 批次与保留界线

本轮按全六任务齐→immutable原ZIP seal→unified initial→收齐失败→集中repair1 seal→受影响复测执行。Windows path lstat ctime是creation、handle fstat ctime是change；[native诊断](<../quality/evidence/batch-round-174/174-windows-stat-diagnosis.json>)证实共同字段及字节相同。repair1仅跨API用共同字段绑定，保留各API before／after完整stamp（含各自ctime），不削弱原字节复核；[首轮失败](<../quality/evidence/batch-round-174/174-initial-findings.json>)全部保留。本次文档更新不新执行tests／compile／format／build／network／SSH／vault，不碰README、AGENTS、app、plan/state/raw。

23正式包open、8Skills draft；公司制度、复杂Office、真实provider／model／cloud／TG／平台和业务正式验收open；Android新JS／APK deferred。noTLS／HTTPS／CA、noexisting mode／permission变更、无PG／pool调大；禁止Docker／WSL／VM／emulator。旧失败与原证明不可重写。

参见[有限使用与CLI](<../operations/12-navigation-evidence174.md>)及[实际验证登记／剩余界线](<../quality/174-batch-functional-verification.md>)。
