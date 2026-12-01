"""Execute only the exact locally verified171 artifact through the existing controller.
Credentials remain solely in the remote private configuration, not this script.
"""
from pathlib import Path
import argparse,hashlib,json,os,stat,sys,subprocess
sys.path.insert(0,'/usr/local/lib/copypaste-release')
import controller as previous
from bundle import read_json,verify_tree
parser=argparse.ArgumentParser();parser.add_argument('--archive',required=True);parser.add_argument('--archive-sha256',required=True);parser.add_argument('--manifest-sha256',required=True);args=parser.parse_args()
assert os.geteuid()==0
os.umask(0o022)  # Match existing0644 tool/site modes without chmod/chown.
archive=Path(args.archive);assert hashlib.sha256(archive.read_bytes()).hexdigest()==args.archive_sha256
previous.ALLOW_WRITABLE_FILESYSTEM_ROOT=True
old=previous.Coordinator(intranet_http=True)
status=old.status()
assert status['committed_release_id']=='r-f1bca0c9715d9930cd4953d6' and status['configuration_id']=='local-server-169' and status['pending_operation']is None and not status['maintenance_closed']
root,manifest=old.staged('r-'+args.manifest_sha256[:24],args.manifest_sha256) if (old.p.root/'releases'/('r-'+args.manifest_sha256[:24])).exists() else (None,None)
# The staging call uses the installed169 controller which does not execute code
# from the incoming package; all bytes are manifest/digest checked first.
if root is None:
 with old.locked():stage=old.stage(archive,args.manifest_sha256)
 root,manifest=old.staged(stage['release_id'],args.manifest_sha256)
new_tools=root/'metadata/release-tools'
expected=('bundle.py','catalog.py','controller.py','telegram_config.py','broker_service.py','pg_native.py')
assert sorted(p.name for p in new_tools.iterdir())==sorted(expected)
receipt_dir=Path('/var/lib/copypaste-release')/('integration171-'+args.manifest_sha256[:12]);assert not receipt_dir.exists();receipt_dir.mkdir(mode=0o700)
source_manifest={r['path']:r for r in manifest['files']}
prior_tools={'bundle.py':'1906490d33e41b753588c6bca95e9a4f994d2473db51eacae7bd869fd92923ad','catalog.py':'2bd85a8b8b9eb89d193040be947b5dd06ac47726ea2f4a907c5cf7f44711c762','controller.py':'5fbb49136dfcb5c79806e4b802e0da421b005299745708b57c06cd6b0b4fc6a9','telegram_config.py':'e1518667dbdeba2a1105a6a7b4d059dab450594e84ff0ef417be20d3ca1303a2','broker_service.py':'d27401f96181c31f4513ed1a5562a682ca3db68ceb4a7ee20b4e117b39aa8bff'}
for name,pin in prior_tools.items():
 assert hashlib.sha256((Path('/usr/local/lib/copypaste-release')/name).read_bytes()).hexdigest()==pin,'Installed tool changed after read-only inventory'
assert hashlib.sha256(Path('/etc/nginx/conf.d/copypaste-release.conf').read_bytes()).hexdigest()=='4f8fb6e182a7f015fe13c9e8ef65e5c6faa844b18590264cf486b8f00e0a2900'
for name in expected:
 incoming=new_tools/name
 assert hashlib.sha256(incoming.read_bytes()).hexdigest()==source_manifest['metadata/release-tools/'+name]['sha256']
 target=Path('/usr/local/lib/copypaste-release')/name
 if target.exists():
  info=target.lstat();assert stat.S_ISREG(info.st_mode)and not target.is_symlink()and info.st_uid==0 and stat.S_IMODE(info.st_mode)==0o644
  backup=receipt_dir/(name+'.previous');backup.write_bytes(target.read_bytes())
  temporary=target.with_name('.171-'+name)
  fd=os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_EXCL,stat.S_IMODE(info.st_mode))
  with os.fdopen(fd,'wb')as f:f.write(incoming.read_bytes());f.flush();os.fsync(f.fileno())
  os.replace(temporary,target)
  assert stat.S_IMODE(target.stat().st_mode)==stat.S_IMODE(info.st_mode)
 else:
  assert name=='pg_native.py'
  fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o644)
  with os.fdopen(fd,'wb')as f:f.write(incoming.read_bytes());f.flush();os.fsync(f.fileno())
# Reloading fresh modules happens in an isolated child, never with a mixed old
# controller/catalog object graph. The child reads no shell-expanded env/DSNs.
child=receipt_dir/'activate.py'
body='''from pathlib import Path
import os,sys,json,stat,subprocess
sys.path.insert(0,"/usr/local/lib/copypaste-release")
import controller,catalog
controller.ALLOW_WRITABLE_FILESYSTEM_ROOT=True
class ExactPG18Effects(controller.NativeEffects):
 def schema(self,environment):
  assert environment.get("CP_ENV")=="intranet"
  env=controller.psql_environment(environment["CP_MIGRATION_DATABASE_URL"],environment,allow_intranet=True)
  raw=self.run(["/opt/copypaste/tools/pgsql18.6-http2/bin/psql","-X","-w","-qAt","--set=ON_ERROR_STOP=1","-c","SELECT coalesce(json_agg(m),'[]'::json)FROM(SELECT name,sha256 FROM public.application_schema_manifest()ORDER BY name)m"],env)
  value=json.loads(raw);assert isinstance(value,list)and len(value)<=1000
  return value
co=controller.Coordinator(intranet_http=True,effects=ExactPG18Effects(intranet_http=True))
identity="r-"+sys.argv[1][:24];pin=sys.argv[1]
assert co.status()["committed_release_id"]=="r-f1bca0c9715d9930cd4953d6" and co.status()["pending_operation"]is None
old_config=Path("/etc/copypaste/configurations/local-server-169")
new_config=old_config.with_name("local-server-171");assert not new_config.exists();new_config.mkdir(mode=0o700)
for source in sorted(old_config.iterdir()):
 assert source.is_file()and not source.is_symlink()
 raw=source.read_bytes()
 if source.name=="api.env":
  values=controller.parse_env(source)
  assert "CP_RELEASE_ID"not in values and "CP_CONFIGURATION_ID"not in values
  if raw and not raw.endswith(bytes([10])):raw += bytes([10])
  raw += ("CP_RELEASE_ID="+identity+chr(10)+"CP_CONFIGURATION_ID=local-server-171"+chr(10)).encode()
 fd=os.open(new_config/source.name,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,"wb")as f:f.write(raw);f.flush();os.fsync(f.fileno())
with co.locked():
 current=co.status()
 assert current["committed_release_id"]=="r-f1bca0c9715d9930cd4953d6" and current["configuration_id"]=="local-server-169" and current["pointers_match_committed"] and current["pending_operation"]is None and not current["maintenance_closed"]
 prior,_=co.configuration("local-server-169")
 assert prior["configuration_sha256"]=="c41883ba8c8133709be3ce75092dfd932f193d0b90a0deb6ac436b624d5f33b3"
 config,_=co.configuration("local-server-171")
 root,manifest=co.staged(identity,pin)
 for n in config["units"]:
  p=co.p.units/catalog.unit(n)
  assert p.read_bytes()==(root/"systemd"/p.name).read_bytes(),"Existing selected app units differ; stop before activation"
 site=co.p.nginx;before=site.read_bytes();info=site.lstat();assert stat.S_ISREG(info.st_mode)and info.st_uid==0 and stat.S_IMODE(info.st_mode)==0o644
 (Path(sys.argv[2])/"nginx.previous").write_bytes(before)
 candidate=catalog.nginx_http_site(config).encode();assert b"https://"not in candidate and b"ssl_certificate"not in candidate
 temp=site.with_name(".copypaste-release171.conf")
 fd=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,stat.S_IMODE(info.st_mode))
 with os.fdopen(fd,"wb")as f:f.write(candidate);f.flush();os.fsync(f.fileno())
 os.replace(temp,site)
 assert stat.S_IMODE(site.stat().st_mode)==stat.S_IMODE(info.st_mode)
 subprocess.run(["/usr/sbin/nginx","-t"],check=True,stdout=subprocess.DEVNULL)
 subprocess.run(["/usr/bin/systemctl","reload","nginx"],check=True)
 result=co.activate(identity,pin,"local-server-171","r-f1bca0c9715d9930cd4953d6",False)
 print(json.dumps({"activation":result,"configuration":{k:config[k]for k in("configuration_id","configuration_sha256","transport","units")},"existing_path_modes_changed":False,"tls_configured":False}))
'''
child.write_text(body,encoding='utf-8')
result=subprocess.run(['/usr/bin/python3','-I','-B',str(child),args.manifest_sha256,str(receipt_dir)],env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','HOME':'/nonexistent'},capture_output=True,text=True,timeout=240)
if result.returncode:print(json.dumps({'passed':False,'exit_code':result.returncode,'diagnostics_retained':str(receipt_dir),'message':'Activation failed; inspect exact pending state and restricted diagnostics, do not replay'}));(receipt_dir/'activation.stdout').write_text(result.stdout);(receipt_dir/'activation.stderr').write_text(result.stderr);raise SystemExit(result.returncode)
print(result.stdout)
