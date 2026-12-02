# 177：保留现有运行基础的HTTP兼容发布（实际记录）

当前[内网HTTP](<http://192.168.196.204:18480>)运行**r-cd0058a1f2acbd84cfb6e0ca / local-server-177**，888文件/schema137。[最终回执](<../quality/evidence/batch-round-177/177-final-verification.json>)为当前事实；先前172/176“未部署”是各自历史边界，不应覆盖当前目标。

## 为什么采用兼容包

176模板增加四ordinary unit对copypaste-db.service的After/Requires，线上172 unit字节不同，原控制器exact-byte preflight会拒绝直接激活。177明确从176五个sealed组件复用字节，从172准确manifest采用四unit字节，新增compatibility元数据生成新release，不改旧包、正常producer或installed tools。future173 dependencies仍未安装。

## 已执行的plan与apply

- [零写plan](<../quality/evidence/batch-round-177/177-deployment-plan-repair2.json>)SHA4218b3d129fad064d2a3565076a276a997af18bd34a92e1eec0a4af4dce77aeb，不取锁、不创建配置或维护门，严格验证current172/configSHA、tool闭包、loaded四unit/NeedDaemonReload=no/site、DB/schema、archive及新目标不存在。
- apply在任何写入前重算plan摘要、原控制器lock内再核，stage全新release和assets，新建local-server-177仅api.env两条发布identity替换。旧配置7文件和所有原有路径的权限不变。
- [操作675f8701415e4cb292041e73a1adad55](<../quality/evidence/batch-round-177/177-activation-repair2.json>)单次committed：关maintenance→停四ordinary→精确核schema137→切双指针→启动及ready→commit。migrate=false，无DB重启/参数变化、无unit/site/tool替换或daemon-reload。旧unit兼容性保留原控制器旧版preflight/rollback条件，但本轮没有执行实际故障回退，不能宣实测回退。
- 新configuration SHA bd4e8e94d5186625c73ec3d26478eb335cecf1abc30c27537773d3b58eeeb675；manifest cd0058a1f2acbd84cfb6e0ca03da98f88ec6e7b229299fbd452380e80e27a8aa；archive SHA99af911b332791d5455353fbfbf441891cbe95ec28f561f5272d355fe19ce495。

任何同一apply再次调用都会因旧expected-current/目标已存在而拒绝，禁止重放。未来版本必须有新声明、源码封存、准确新包和计划，不套用这次旧pin；unknown/partial先读取status/pending，按原recover协议，不自动删除新目录或改指针。

## 独立核验

[只读目标核验](<../quality/evidence/batch-round-177/177-deployment-verification-repair4.json>)证明：committed/no pending/gate/pointersmatch，五owned active/enabled，全部75原运行service仍在；DBPID899938未变。旧172config、四unit、installed6tools、Nginx site以及模式/owner/xattr前后相同，root0777保留。Web及匿名API no-store、internalready/health/ready、externalhealth404、3个静态hash/gzip/解压/一年cache、双低权限PG角色/137schema/hash/80conn128MB/durability3on与新身份结构化日志通过。

旧site提供max-age=31536000而没有immutable directive，观察器如实报告，不改site来迎合更强断言。PG inet输出127.0.0.1/32按精确hostmask核验，拒127/8等宽网段。

## 观察器来源与安全

产物与单次激活使用repair2，后续repair3/4仅观察器错误修复，执行于新建root-owned目录的准确SHA副本，installed172闭包未改。观察器修复不等于新应用发布，不重组装或再次激活。只读请求/DB查询未读公开业务记录或凭据，所有public输出只含固定状态与摘要。

noTLS/HTTPS/CA、noexistingpermissionschange、noDocker/WSL/VM/emulator，pool10/1/statement15s和PG/worker不调大。新配置/新目录按创建规范0600/0700，不给旧路径chmod/chown。23formalopen/eightdraft、CF域名、PG收益调优、AndroidJS/APK及真实公司/外部/平台/模型验收开放。此次匿名浏览器守护进程无法启动，[未取得新截图](<../quality/evidence/batch-round-177/177-browser-unavailable.json>)，HTTP通过不是visual/business签署。
