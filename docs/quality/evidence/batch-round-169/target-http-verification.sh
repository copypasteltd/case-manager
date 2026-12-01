#!/usr/bin/env bash
set -euo pipefail
python3 -I -B - <<'PY'
from pathlib import Path
import sys,os,json,stat,subprocess,hashlib,urllib.request
sys.path.insert(0,"/usr/local/lib/copypaste-release")
import controller
from bundle import file_sha
controller.ALLOW_WRITABLE_FILESYSTEM_ROOT=True
co=controller.Coordinator(intranet_http=True)
status=co.status();release="r-f1bca0c9715d9930cd4953d6";manifest="f1bca0c9715d9930cd4953d6035c0a99839b155865fec18539d87ea0305bb390"
assert status["committed_release_id"]==release and status["configuration_id"]=="local-server-169" and status["pointers_match_committed"]and not status["maintenance_closed"]and status["pending_operation"]is None
config,_=co.configuration("local-server-169");root,value=co.staged(release,manifest)
units=["copypaste-db.service",*["copypaste-release-"+n+".service"for n in config["units"]]]
clean={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","HOME":"/nonexistent"}
def run(args,env=None,input=None):
 p=subprocess.run(args,env={**clean,**(env or {})},input=input,capture_output=True,timeout=60)
 assert p.returncode==0,"Owned verification command failed; inspect restricted diagnostics"
 return p.stdout.decode()
for n in units:
 run(["/usr/bin/systemctl","is-active","--quiet",n]);run(["/usr/bin/systemctl","is-enabled","--quiet",n])
nginx=run(["/usr/sbin/nginx","-T"]);assert "# configuration file /etc/nginx/conf.d/copypaste-release.conf:"in nginx
site=co.p.nginx.read_text();assert "listen 192.168.196.204:18480;"in site and "ssl_certificate"not in site and "https://"not in site
http=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def get(url):
 with http.open(url,timeout=10)as r:return r.status,r.read(2000000)
assert json.loads(get("http://127.0.0.1:18440/health/ready")[1])=={"status":"ready"}
code,html=get("http://192.168.196.204:18480/");assert code==200 and b"<html"in html.lower()
code,api=get("http://192.168.196.204:18480/v1/auth/miniapps");json.loads(api);assert code==200
try:get("http://192.168.196.204:18480/health/ready");raise AssertionError("Public health was exposed")
except urllib.error.HTTPError as e:assert e.code==404
sql="SELECT json_build_object('version',current_setting('server_version_num')::int,'host',inet_server_addr()::text,'port',inet_server_port(),'db',current_database(),'role',current_user,'ssl',(SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid()),'elevated',(SELECT rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls FROM pg_roles WHERE rolname=current_user),'trgm',EXISTS(SELECT 1 FROM pg_extension WHERE extname='pg_trgm'),'schema',(SELECT coalesce(json_agg(m),'[]'::json) FROM (SELECT name,sha256 FROM public.application_schema_manifest() ORDER BY name)m))::text;"
db_checks=[]
for filename,key,role in (("api.env","CP_DATABASE_URL","copypaste_app"),("migration.env","CP_MIGRATION_DATABASE_URL","copypaste_migrator")):
 vals=controller.parse_env(Path("/etc/copypaste/configurations/local-server-169")/filename);env=controller.psql_environment(vals[key],allow_intranet=True);env["PGOPTIONS"]="-c default_transaction_read_only=on"
 observed=json.loads(run(["/opt/copypaste/tools/pgsql18.6-http2/bin/psql","-X","-w","-qAt","--set=ON_ERROR_STOP=1","-c",sql],env))
 assert observed["version"]>=180000 and observed["host"] in ("127.0.0.1", "127.0.0.1/32")and observed["port"]==18432 and observed["db"]=="copypaste"and observed["role"]==role
 assert observed["ssl"]is False and observed["elevated"]is False and observed["trgm"]and observed["schema"]==value["schema"]
 db_checks.append({"role":role,"postgres_major":observed["version"]//10000,"loopback":True,"ssl":False,"elevated":False,"exact_schema_entries":len(observed["schema"])})
# First ordinary administrator initialization: no seed data, no MFA enrollment.
receipt=Path("/var/lib/copypaste-bootstrap-local169/administrator.json")
if not receipt.exists():
 migration=controller.parse_env(Path("/etc/copypaste/configurations/local-server-169/migration.env"))
 password=Path("/var/lib/copypaste-bootstrap-local169/bootstrap-password").read_bytes()
 raw=run([str(root/"bin/platform"),"bootstrap","--organization","CopyPaste","--login","admin","--name","Administrator"],migration,password)
 admin=json.loads(raw);fd=os.open(receipt,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,"wb")as f:f.write((json.dumps({"login":"admin",**admin})+"\n").encode())
else:admin=json.loads(receipt.read_bytes())
password=Path("/var/lib/copypaste-bootstrap-local169/bootstrap-password").read_text().strip()
request=urllib.request.Request("http://192.168.196.204:18480/v1/auth/login",data=json.dumps({"login":"admin","password":password,"device_type":"web"}).encode(),headers={"Content-Type":"application/json","Origin":"http://192.168.196.204:18480"},method="POST")
with http.open(request,timeout=20)as response:login=json.loads(response.read())
assert login["data"]["step"]=="mfa_enroll"
services=run(["/usr/bin/systemctl","list-units","--type=service","--state=running","--no-legend","--no-pager"])
print(json.dumps({"deployed":True,"transport":"intranet-http","origin":"http://192.168.196.204:18480","release_id":release,"manifest_sha256":manifest,"configuration_sha256":config["configuration_sha256"],"status":status,"units_active_enabled":units,"migrations":len(value["schema"]),"database_checks":db_checks,"http_web":True,"http_api":True,"loopback_ready":True,"external_health_hidden":True,"administrator":{"login":"admin","password_verified":True,"next_step":"mfa_enroll","mfa_enrolled":False,"password_printed":False,"password_path":"/var/lib/copypaste-bootstrap-local169/bootstrap-password"},"tls_configured":False,"new_ca_path_exists":Path("/etc/ssl/copypaste").exists(),"filesystem_root_mode":oct(stat.S_IMODE(Path("/").stat().st_mode)),"old_pg_toolchain_modes":[oct(stat.S_IMODE(Path(p).stat().st_mode))for p in ("/opt/copypaste/tools/pgsql18.6","/opt/copypaste/tools/pgsql18.6/bin")],"running_service_names":[line.split()[0]for line in services.splitlines()],"production_ready":False}))
PY
