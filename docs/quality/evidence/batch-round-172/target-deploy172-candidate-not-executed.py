"""Deploy only a fully verified172 artifact through existing171 release tools.
No bootstrap, TLS, prior mode or old private configuration changes.
"""
from pathlib import Path
import argparse,hashlib,json,os,stat,sys
sys.path.insert(0,"/usr/local/lib/copypaste-release")
import controller,catalog
p=argparse.ArgumentParser();p.add_argument("--archive",required=True);p.add_argument("--archive-sha256",required=True);p.add_argument("--manifest",required=True);a=p.parse_args()
assert os.geteuid()==0
os.umask(0o022);controller.ALLOW_WRITABLE_FILESYSTEM_ROOT=True
class ExactPG18Effects(controller.NativeEffects):
 def schema(self,e):
  assert e.get("CP_ENV")=="intranet"
  env=controller.psql_environment(e["CP_MIGRATION_DATABASE_URL"],e,allow_intranet=True)
  raw=self.run(["/opt/copypaste/tools/pgsql18.6-http2/bin/psql","-X","-w","-qAt","--set=ON_ERROR_STOP=1","-c","SELECT coalesce(json_agg(m),'[]'::json)FROM(SELECT name,sha256 FROM public.application_schema_manifest()ORDER BY name)m"],env)
  v=json.loads(raw);assert isinstance(v,list)and len(v)==137;return v
co=controller.Coordinator(intranet_http=True,effects=ExactPG18Effects(intranet_http=True))
archive=Path(a.archive);assert hashlib.sha256(archive.read_bytes()).hexdigest()==a.archive_sha256
identity="r-"+a.manifest[:24]
with co.locked():
 before=co.status();assert before["committed_release_id"]=="r-c1d3e58479d3c1880690524a"and before["configuration_id"]=="local-server-171"and before["pending_operation"]is None and not before["maintenance_closed"]and before["pointers_match_committed"]
 previous,_=co.configuration("local-server-171");assert previous["configuration_sha256"]=="e8563a3504b8801430838b651b635547525a62e031ebf93317282ffd9736881d"
 stage=co.stage(archive,a.manifest);root,manifest=co.staged(identity,a.manifest)
 assert len(manifest["schema"])==137
 for name in catalog.RELEASE_TOOLS:
  assert(co.p.tools/name).read_bytes()==(root/"metadata/release-tools"/name).read_bytes(),"Installed release tool source drift; separate review required"
 old=co.p.config_root/"configurations/local-server-171";new=old.with_name("local-server-172");assert not new.exists();new.mkdir(mode=0o700)
 for path in sorted(old.iterdir()):
  assert path.is_file()and not path.is_symlink()
  raw=path.read_bytes()
  if path.name=="api.env":
   e=controller.parse_env(path);assert e["CP_RELEASE_ID"]==before["committed_release_id"]and e["CP_CONFIGURATION_ID"]=="local-server-171"
   lines=raw.decode().splitlines();lines=["CP_RELEASE_ID="+identity if x.startswith("CP_RELEASE_ID=")else"CP_CONFIGURATION_ID=local-server-172"if x.startswith("CP_CONFIGURATION_ID=")else x for x in lines];raw=(chr(10).join(lines)+chr(10)).encode()
  fd=os.open(new/path.name,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
  with os.fdopen(fd,"wb")as f:f.write(raw);f.flush();os.fsync(f.fileno())
 config,_=co.configuration("local-server-172")
 for n in config["units"]:
  assert(co.p.units/catalog.unit(n)).read_bytes()==(root/"systemd"/catalog.unit(n)).read_bytes()
 assert co.p.nginx.read_text()==catalog.nginx_http_site(config),"Site drift; no automatic replacement"
 result=co.activate(identity,a.manifest,"local-server-172","r-c1d3e58479d3c1880690524a",False)
 print(json.dumps({"increment":172,"activation":result,"configuration_id":config["configuration_id"],"configuration_sha256":config["configuration_sha256"],"release_tools_unchanged":True,"site_units_unchanged":True,"prior_config_unchanged":True,"existing_path_permissions_changed":False,"tls_configured":False,"schema":137,"production_ready":False}))
