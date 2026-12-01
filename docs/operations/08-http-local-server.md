# 169：Local-server内网HTTP已部署（正式验收partial）

## 地址、版本与真实状态

入口：[http://192.168.196.204:18480](<http://192.168.196.204:18480>)。当前准确release为r-f1bca0c9715d9930cd4953d6，manifest SHA256为f1bca0c9715d9930cd4953d6035c0a99839b155865fec18539d87ea0305bb390；schema137／806文件。配置local-server-169，配置SHA256为c41883ba8c8133709be3ce75092dfd932f193d0b90a0deb6ac436b624d5f33b3（准确值以原始回执为准）。操作817256b1e3844fc89e5d229e63d3201a已committed，无pending或维护gate。

原始非秘密结果见[HTTP部署回执](<../quality/evidence/batch-round-169/169-http-deployment.json>)与[HTTP验证回执](<../quality/evidence/batch-round-169/169-http-verification.json>)。独立DB＋api／notification／subscription／report-export五个服务均active且enabled，Web由Nginx静态提供。Web、API及内部ready返回200，公开health返回404；服务器外Node客户端同样读取200并确认实际HTML。部署前68个运行服务全部保留，新增五个后为73，没有重启无关服务。文档作者只据主线实际回执更新，没有重跑测试、SSH、Vault、网络或浏览器。

PG18.6绑定loopback18432、ssl-off／SCRAM，普通runtime与migrator独立且无高权；全部137项迁移名称／摘要一致，pg_trgm可用。API仅loopback18440，对外仅获批内网18480。旧PG14、80／443及无关业务保留。

## 首次失败与准确人工续接

不能把实际部署简写为一次apply成功：首次bootstrap仅建五个OS用户，尚未创建DB时，因psql误加载PG lib14失败。主线保留原始失败与阶段，新增独立工具副本/opt/copypaste/tools/pgsql18.6-http2及owned psql launcher，使lib18与PG18匹配；原始二进制、root0777和旧PG工具0700等既有模式不改。依据准确已完成阶段人工续接并完成，不删除owned失败证据或冒认旧路径。

发布前修复全批封存repair9共2878源码，发布88通过／4原生Linux跳过、bootstrap38通过、platform检查通过。repair9仅修bootstrap测试posix兼容，不进入服务器包；repair8准确包输入未漂移，三个Go程序、Web和runtime构建通过。旧repair6／5及失败原始记录不改写为当前包。

## 当前HTTP与权限范围

按用户明确要求，显式CP_ENV=intranet，**零TLS／HTTPS／CA创建或配置**，没有修改任何existing路径权限。用户接受的root0777仅经显式anchor兼容，其他祖先／归属／禁symlink限制保留；独立/run锁不修改/run/lock1777。不回滚、改写或抢占既有网站和80／443。

HTTP没有传输加密，仅在用户批准的内网使用，不等于production安全验收。Cloudflare由用户后续自行配置；尚不声称已由CF代理或加密。接入CF时必须显式核对CP_PUBLIC_ORIGIN、allowed origins与实际外部URL及cookie／CSRF边界，**不能仅盲信X-Forwarded-*等请求头**或假设当前HTTP配置自动适配域名。

## 管理员第一次使用与秘密

管理员已通过正式bootstrap创建并验证密码，下一步为mfa_enroll，**尚未enroll MFA**。初始system_admin是配置权限，不自动等于业务全权；本人完成MFA并独立保存恢复码后，再明确授必要业务角色。未使用dev-seed或默认admin/admin，密码未打印。

root私有密码文件位于`/var/lib/copypaste-bootstrap-local169/bootstrap-password`，用户可经SSH使用sudo私密读取；不保存Vault、不打印到本会话，仅由已批准私密渠道取用；不可复制到公开文档、Git、manifest或日志。不要把密码、DSN、恢复码、Vault值放argv或聊天；实现和实际部署回执已经以用户指定的Git作者身份提交并推送至main，准确提交`d2a6f6fdbc9021797266be8bc7407f1ad0ab045e`；该提交不等于全部正式业务验收。

## 后续维护与未验收

当前不再等待旧ACL凭据文件恢复或Git身份，SSH已通过新鲜Vault值经stdin合法恢复。fresh部署的保守顺序仍是先bootstrap成功，再创建任何/var/lib/copypaste-release状态目录，哪怕空目录也不能提前创建；现有部署维护按准确current／operation记录，不重新bootstrap或重置密码。

systemd249仍不满足broker最低255，broker／agent不启；cloud／TG／model无配置继续停用，模板文件不能伪报生成。23正式工作包、八项源码draft、真实业务／cloud／模型／TG／平台／正式Android验收仍开放，Android新包延期，五项exclude不变。HTTP就绪／密码校验不是完整业务验收或MFA完成；旧浏览器JobObject失败和缺交互媒体不改写，SSR不是交互证据。

[169验证记录](<../quality/169-batch-functional-verification.md>) · [主线部署补充](<../development/169-target-deployment-followup.md>) · [23项正式余项](<../delivery/05-functional-closure-169.md>)
