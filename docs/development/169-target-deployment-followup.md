# 169目标部署补充：内网HTTP已部署（C169-08/09，正式验收partial）

## 当前实际交付

- HTTP入口：[http://192.168.196.204:18480](<http://192.168.196.204:18480>)；当前`r-f1bca0c9715d9930cd4953d6`（137迁移／806文件），配置`local-server-169`。
- DB／API／notification／subscription／report-export五服务active-enabled，维护gate已开放、无pending；API loopback18440，PG18.6 loopback18432。
- Web、公开API与内部ready200，公开health404；客户端机器HTTP GET也取得200且HTML文档。两数据库身份均无super／createdb／createrole／replication／bypass，高权不混用；全部137名称和摘要准确一致、pg_trgm可用。
- 管理员`admin`密码已通过真实HTTP验证，下一步`mfa_enroll`，未代用户绑定。密码仅在服务器root私有文件，未打印、未写Vault／Git；未使用dev-seed。
- 零TLS／CA／HTTPS配置，根目录0777与旧工具0700保持；部署前68个运行服务全部仍运行，仅新增本应用五服务并reload Nginx新18480站点。
- 实际回执：[部署](<../quality/evidence/batch-round-169/169-http-deployment.json>) · [验证](<../quality/evidence/batch-round-169/169-http-verification.json>)。以下前置失败记录保留时间边界，不应读为仍未部署。

## 早期前置阶段事实（历史保留）

用户明确重试SSH及继续部署后，已用密码库值经进程stdin认证，校验原已确认的主机指纹，连接成功。旧暂存文件PermissionError属于本机调用依赖，不是服务器密码错误；不再读取该旧文件、不复制凭据到新文件、不改其权限。Git身份已按本次直接授权仅在仓库设置。

目标保持Ubuntu22.04/systemd249，独立Node22.23.4/Go1.27.3/PG18.6可用；本次已原生安装pg_trgm扩展文件，但未初始化新数据库。选定18432/18440/18443在首次复盘时空闲，旧PG14和无关业务未动。准确工具已上传并核SHA；首次bootstrap plan被可信路径门禁拒绝，没有执行apply。

## 发现及代码任务

1. **完整URI仅放PGDATABASE不会被libpq默认值展开。** 目标PG18.6 synthetic URI请求127.0.0.1:1的非秘密探针退出2，未尝试指定port1、却尝试默认5432；未连接实际数据库、未输出真实DSN。bootstrap运行身份检查和release schema检查均有同类调用，C169-08改为严格解析后显式净化PGHOST/PGPORT/PGUSER/PGPASSWORD/PGDATABASE纯库名及TLS参数环境，不把秘密送进argv或日志。
2. **共享锁目录与可信路径冲突。** 目标/run/lock为root1777，secure_chain应继续拒绝。bootstrap改为/run下独立准确锁，不chmod共享/run/lock，不减少root/non-writable/no-symlink校验。
3. **用户明确保留现有路径权限。** 目标根目录/为root0777，用户拒绝任何权限修改并明确接受此现状；C169-09增加显式仅根anchor的兼容选项，不执行chmod，不修改其他路径校验默认行为，不启用broker。
4. **用户明确禁止TLS/HTTPS。** 当前目标改为私网HTTP `http://192.168.196.204:18480`，API loopback18440、PG loopback18432；显式CP_ENV=intranet，不创建CA／证书／TLS配置，不启用443或跳转。普通production默认要求仍保留，当前只运行四个普通服务和静态Web，CF后续由用户配置。

## 执行顺序与证据边界

全批连接调用、锁目录及所有便携fixture写齐后新封存repair7，统一检查并集中修复；已有repair6源码/30条结果/产物均保持原字节，不冒充包含C169-08。代码修复完成后需新服务器包，目标也需安装新准确bootstrap工具，再重新plan。

保留首次失败：旧PG安装目录0700导致服务用户无法遍历；按用户要求没有chmod旧目录，新建逐文件摘要一致的PG副本1672文件。随后首次apply只建五OS用户、尚未创建DB时，psql因原RUNPATH0700目录不可达误载系统libpq14失败；保留incomplete回执，专用PG18副本的psql launcher固定匹配lib18、保留原二进制且模式不变，再核对准确已完成阶段人工续接。没有删除旧失败、没有虚构一遍apply成功。

release8构建成功；repair9仅修bootstrap Windows测试的POSIX路径比较（不在服务器包输入），所有打包输入已逐字验证未漂移。最新2878源码封存后发布88通过／4Linux-only跳过、bootstrap38通过、platform通过；原repair7/8失败回执保留。目标HTTP上线按新要求执行，不启systemd249不支持的broker或无配置cloud/model/TG，正式23工作包保持open。
