"""One-shot manual continuation of the observed pre-database owned failure.
No adoption of unknown resources, TLS, system permission changes or data removal.
"""
from pathlib import Path
import importlib.util,json,os,secrets,base64,time,stat,subprocess
SOURCE=Path("/usr/local/lib/copypaste-bootstrap-169-http8/local_server.py")
spec=importlib.util.spec_from_file_location("owned_http_bootstrap",SOURCE);b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
b.ALLOW_WRITABLE_FILESYSTEM_ROOT=True;b.PG=Path("/opt/copypaste/tools/pgsql18.6-http2")
os.umask(0o077)
boot=b.Bootstrap(intranet_http=True)
with boot.locked():
 receipt=json.loads((b.STATE/"receipt.json").read_bytes())
 assert receipt["owner"]==b.OWNER and receipt["phase"]=="incomplete" and receipt["source_sha256"]==b.file_sha(SOURCE)
 assert receipt.get("files")=={} and set(receipt["users"])==set(b.USERS)
 assert all(receipt.get(k)==v for k,v in boot.policy().items())
 assert set(p.name for p in b.STATE.iterdir())=={"receipt.json"}
 for p in (b.DB,b.CONFIG,b.UNIT):assert not p.exists()and not p.is_symlink()
 boot.require_no_deployment();boot.require_absent_units()
 for name,expected in receipt["users"].items():assert boot.effects.account(name)==expected
 prerequisites=boot.prerequisites();boot.probe_database_tools()
 receipt["manual_continuation"]={"original_plan_sha256":receipt["plan_sha256"],"original_postgres_binaries_sha256":receipt["postgres_binaries_sha256"],"reason":"Exact pre-database tool probe failure; dedicated psql resolves matching libpq through owned launcher; no existing modes changed","previous_phase":"incomplete","database_previously_created":False}
 receipt["postgres_binaries_sha256"]=prerequisites["postgres_binaries_sha256"]
 b.replace_receipt(b.STATE/"receipt.json",receipt)
 db=receipt["users"]["copypaste-db"]
 b.DB.mkdir(mode=0o700);os.chown(b.DB,db["uid"],db["gid"])
 (b.DB/"socket").mkdir(mode=0o700);os.chown(b.DB/"socket",db["uid"],db["gid"])
 for parent in (b.CONFIG.parent.parent,b.CONFIG.parent):
  if not parent.exists():parent.mkdir(mode=0o755 if parent==b.CONFIG.parent.parent else 0o700)
 b.CONFIG.mkdir(mode=0o700)
 private={"app":secrets.token_hex(32),"migrator":secrets.token_hex(32),"cursor":secrets.token_hex(32),"mfa":base64.b64encode(secrets.token_bytes(32)).decode()}
 b.write_new(b.STATE/"secrets.json",b.canonical(private));b.write_new(b.STATE/"bootstrap-password",(secrets.token_urlsafe(36)+"\n").encode())
 boot.effects.run(["/usr/sbin/runuser","-u","copypaste-db","--",str(b.PG/"bin/initdb"),"-D",str(b.DB/"data"),"--username=copypaste_dbadmin","--auth-local=peer","--auth-host=reject","--encoding=UTF8","--locale=C.UTF-8","--no-instructions"],timeout=180)
 for name,data in (("postgresql.conf",b.postgres_config(intranet_http=True)),("pg_hba.conf",b.hba(intranet_http=True)),("pg_ident.conf",b"copypaste_bootstrap copypaste-db copypaste_dbadmin\n")):
  path=b.DB/"data"/name;assert path.is_file()and not path.is_symlink()and path.stat().st_uid==db["uid"]
  with path.open("wb")as f:f.write(data);f.flush();os.fsync(f.fileno())
 b.write_new(b.UNIT,b.db_unit(intranet_http=True),0o644)
 boot.require_no_deployment(prepared=True)
 boot.effects.run(["/usr/bin/systemctl","daemon-reload"]);boot.verify_effective_db_unit();boot.effects.run(["/usr/bin/systemctl","start","copypaste-db.service"])
 for attempt in range(60):
  code,_=boot.psql("postgres","SELECT 1;",allowed=(0,2))
  if code==0:break
  assert attempt<59;time.sleep(.25)
 boot.psql("postgres",b.database_sql(private));boot.psql("copypaste",b.grants_sql());boot.verify_database(private)
 for name,data in boot.generated_configurations(private).items():b.write_new(b.CONFIG/name,data)
 boot.effects.run(["/usr/bin/systemctl","enable","copypaste-db.service"])
 owned=[b.UNIT,b.STATE/"secrets.json",b.STATE/"bootstrap-password",*(b.DB/"data"/n for n in ("postgresql.conf","pg_hba.conf","pg_ident.conf")),*sorted(b.CONFIG.iterdir())]
 for path in owned:
  i=path.lstat();receipt["files"][str(path)]={"sha256":b.file_sha(path),"uid":i.st_uid,"gid":i.st_gid,"mode":stat.S_IMODE(i.st_mode)}
 receipt["directories"]={}
 for path in (b.STATE,b.DB,b.DB/"data",b.DB/"socket",b.CONFIG):
  i=path.lstat();receipt["directories"][str(path)]={"uid":i.st_uid,"gid":i.st_gid,"mode":stat.S_IMODE(i.st_mode)}
 receipt["phase"]="complete";b.replace_receipt(b.STATE/"receipt.json",receipt);boot.verify_manifest(receipt);boot.verify_effective_db_unit()
 print(json.dumps({**boot.public_receipt("prepared"),"manual_owned_continuation":True,"tls_configured":False,"existing_permissions_changed":False}))
