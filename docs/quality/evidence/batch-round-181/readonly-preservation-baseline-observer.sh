#!/usr/bin/env bash
set -euo pipefail
/usr/bin/python3 -I -B - <<'PY'
from pathlib import Path
import sys,json,os,stat,hashlib,subprocess,urllib.request
sys.dont_write_bytecode=True
pins={"bundle.py":"1906490d33e41b753588c6bca95e9a4f994d2473db51eacae7bd869fd92923ad","catalog.py":"ca86a70dd92441a4cc600e94c3851d1f0aaa8855e54ceb06f61fdac671dd5232","controller.py":"503ae008ac66222e46d205ad8574dc7fe5b931f51667995e917236d0a037b049","pg_native.py":"4b91b11190b9b5300531c3443992f4f46b330c38e71e2ce4a0367dd4c463f831","telegram_config.py":"e1518667dbdeba2a1105a6a7b4d059dab450594e84ff0ef417be20d3ca1303a2","broker_service.py":"6e5af06f40a8ccd4703a37ef244ea17de81c77579ed20aa2225c396a4751deb7"}
for name,pin in pins.items():
 p=Path("/usr/local/lib/copypaste-release")/name;i=p.lstat();assert stat.S_ISREG(i.st_mode)and not p.is_symlink()and i.st_nlink==1 and i.st_uid==0 and not i.st_mode&0o022 and hashlib.sha256(p.read_bytes()).hexdigest()==pin
sys.path.insert(0,"/usr/local/lib/copypaste-release");import controller
controller.ALLOW_WRITABLE_FILESYSTEM_ROOT=True;co=controller.Coordinator(intranet_http=True);status=co.status();assert status["committed_release_id"]=="r-cd0058a1f2acbd84cfb6e0ca"and status["configuration_id"]=="local-server-177"and status["pending_operation"]is None and not status["maintenance_closed"]and status["pointers_match_committed"]
cfg,_=co.configuration("local-server-177");assert cfg["configuration_sha256"]=="bd4e8e94d5186625c73ec3d26478eb335cecf1abc30c27537773d3b58eeeb675"
sha=lambda b:hashlib.sha256(b).hexdigest()
def xattrs(p):
 rows=[[name,sha(os.getxattr(p,name,follow_symlinks=False))]for name in sorted(os.listxattr(p,follow_symlinks=False))]
 return sha((json.dumps(rows,sort_keys=True,separators=(",",":"),ensure_ascii=False)+chr(10)).encode())
def fact(p):
 p=Path(p);i=p.lstat();return {"path":str(p),"mode":oct(stat.S_IMODE(i.st_mode)),"uid":i.st_uid,"gid":i.st_gid,"symlink":p.is_symlink(),"sha256":sha(p.read_bytes())if p.is_file()and not p.is_symlink()else None,"xattr_sha256":xattrs(p)}
def props(name):
 keys="Id,MainPID,LoadState,ActiveState,SubState,UnitFileState,FragmentPath,DropInPaths,After,Requires,NeedDaemonReload"
 raw=subprocess.check_output(["/usr/bin/systemctl","show",name,"--property="+keys],text=True,timeout=10);return dict(line.split("=",1)for line in raw.splitlines())
units=[]
for name in cfg["units"]:
 p=Path("/etc/systemd/system")/controller.unit(name);row=fact(p);row.update(name=name,installed_sha256=row["sha256"],loaded_properties="".join(k+"="+v+chr(10)for k,v in props(p.name).items()));units.append(row)
configroot=Path("/etc/copypaste/configurations/local-server-177");configfiles=[]
for p in sorted(configroot.iterdir()):
 assert p.is_file()and not p.is_symlink();row=fact(p);row["name"]=p.name;configfiles.append(row)
paths=["/","/opt/copypaste","/etc/copypaste","/usr/local/lib/copypaste-release","/etc/nginx/conf.d/copypaste-release.conf","/opt/copypaste/tools/pgsql18.6-http2/bin/psql"]
modefacts=[fact(p)for p in paths];tools=[dict(name=p.name,**fact(p))for p in sorted(Path("/usr/local/lib/copypaste-release").glob("*.py"))]
dbp=Path("/etc/systemd/system/copypaste-db.service");dbprops=props(dbp.name);dbbasis={**fact(dbp),"name":dbp.name,"properties":dbprops,"text":dbp.read_text()}
running=subprocess.check_output(["/usr/bin/systemctl","list-units","--type=service","--state=running","--no-legend","--no-pager","--plain"],text=True,timeout=15);names=[l.split()[0]for l in running.splitlines()if l.split()]
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}));ready=json.loads(opener.open("http://127.0.0.1:18440/health/ready",timeout=5).read(4096));assert ready=={"status":"ready"}
print(json.dumps({"increment":181,"kind":"fresh-readonly-preservation-baseline","status":status,"configuration":{k:cfg[k]for k in("configuration_id","configuration_sha256","transport","units")},"units":units,"path_modes":modefacts,"installed_tools":tools,"running_service_names":names,"running_service_count":len(names),"prior_config_inventory":configfiles,"prior_configuration_files":configfiles,"prior_configuration_directory":fact(configroot),"prior_config_root_sha256":cfg["configuration_sha256"],"config_dir_mode":fact(configroot),"db_unit_basis":dbbasis,"database_unit":dbbasis,"internal_ready":True,"readiness_endpoint":"/health/ready","initial_observer_readyz_not_a_service_route":True,"new_configuration_absent":not Path("/etc/copypaste/configurations/local-server-181").exists(),"writes":False,"existing_modes_changed":False,"services_restarted":False,"secrets_printed":False}))
PY
