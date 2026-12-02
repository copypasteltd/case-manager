# 174候选完整波：有限导航体验与未来内容证据（设计，未实现）

本设计承接[170积压](<170-optimization-backlog.json>)OPT15／32及173源码核验过程的只读盘点，不改变173已封存source、producer或raw。当前172已部署；173工具／未来unit的独立验证不等于安装。以下仅未来完整批次候选，不称实现／通过。

## 有限导航3任务（OPT15子范围）

1. Promise-aware shared-mobile导航结果：复用canonicalroute，固定安全错误、同目标pending防重复、settled后显式重试、hide不显示旧error；纳入[page helper](<../../app/mobile/src/platform/page.ts>)、[UI入口](<../../app/mobile/src/ui.tsx>)及[项目／申请列表](<../../app/mobile/src/pages/list/index.tsx>)直接navigateTo。WebBrowserRouter同步导航不伪装TaroPromise，其它直接调用不冒称已全站覆盖。新增纯controller＋fixtures，同步validationthrow／reject／doubleclick／retry／hide全域。
2. 仅项目／申请列表的非敏感状态筛选URL：[Projects](<../../app/web/src/Projects.tsx>)、[Requests](<../../app/web/src/Requests.tsx>)及sharedmobilelist；共享codec仅允许各scope白名单state，拒绝未知／重复／超长参数为default，POP/forward更新控件与querykey，变化清分页。q、名字／标题／人员／正文／表单／凭据不进入URL/history/storage，敏感搜索仅活页内存；其它列表不顺带承诺。
3. 同一活会话返回元数据：仅有限数字页深／scroll和上述state，不存records／amounts／titles／authorization／opaque cursor。返回重新读取/me和list后恢复位置，失败不回填旧事实；保留mobilehide清空，logout／身份切换与WebApp现清缓存同界失效。源码消费者含sharedlist/detail/page/UI、AndroidScrollViewadapter，WebProjects/Requests/App；Android源码支持不是新JS/APK。fixtures覆盖详情返回／POP／forward／deep-linkfallback／bounds／refresherror／logout。

## 未来内容证据2任务（OPT32子范围）

1. 新独立future_attempt.py的显式futureopt-in seal／verify／restore。首版完整manifest＋按原字节SHA256去重objects，无parentinheritance／GC／旧ZIPmigration。manifest固定increment/attempt、全路径/size/objecthash、plan/runnerhash、现有sorted(path+NUL+sha+NUL)source_sha256。独占create，已有object核对，manifest最后发布；restore固定manifesthash、先验证所有对象再写不存在的新目录，不覆盖checkout或旧证据，不执行恢复内容。拒绝traversal／盘符UNCADS／symlinkjunction／Windowscase-conflicts／超countbytes。fixture写齐CRLFBOMbinaryexactrestore、dedup、删除不继承、duplicateattemptrefusal、missing/tamper、sourcedrift、中断不发成功manifest、existingtargetrefused。
2. 新独立evidence_history.py仅消费显式本地来源，JSON／Markdownstdout，不扫全部旧档案，不接currentstate自动晋升。每fact来源SHA＋JSONpointer；freeze／packagingincrement／businessincrement／schema／APK／firstfailure／fresh-reused-deferred分列，冲突并列。缺localfile/tagobject=unavailable_local，不推断remote不存在。fixtures覆盖APK/business/schema区分、旧fail保留、cache不fresh、missinglocaltag不假远端、hash/pointerdrift拒绝、sourcebytes前后不变。

## 批次和不变量

五任务如纳入下一轮须先完整34OPT/23GAP/TODO盘点、source/consumer/fixture/tool声明，齐后rawseal再统一checks，收齐失败集中repair。未来opt-in producer不改169/170/171/172/173现ZIP、旧receipt、九freeze、APK或tags。公司规则、复杂Office与实provider/model/cloud/platform和23formalacceptance分别open，8Skillsdraft、AndroidnewJS/APKdeferred；noTLS／HTTPS／CA／existingmodechange、noDocker/WSL/VM/emulator。性能9/10/11/13仍须测量先行，不能凭本设计调参数。
