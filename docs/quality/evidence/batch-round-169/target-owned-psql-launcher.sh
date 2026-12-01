#!/usr/bin/env bash
set -euo pipefail
umask 022
python3 - <<'PY'
from pathlib import Path
import os,hashlib,json,stat,subprocess
prefix=Path("/opt/copypaste/tools/pgsql18.6-http2")
p=prefix/"bin/psql"; original=prefix/"bin/psql-original"
assert not original.exists()and not original.is_symlink()
raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()=="f2c7003b70de49f767e1820c7fc87e16da5e33d2cd62ffd6bd605c11be1ed157"
mode=stat.S_IMODE(p.stat().st_mode);assert mode==0o755
text=b'#!/bin/sh\nexec /usr/bin/env LD_LIBRARY_PATH=/opt/copypaste/tools/pgsql18.6-http2/lib /opt/copypaste/tools/pgsql18.6-http2/bin/psql-original "$@"\n'
t=prefix/"bin/.psql-owned-launcher"
fd=os.open(t,os.O_WRONLY|os.O_CREAT|os.O_EXCL,mode)
with os.fdopen(fd,"wb")as f:f.write(text);f.flush();os.fsync(f.fileno())
p.rename(original);t.rename(p)
assert stat.S_IMODE(p.stat().st_mode)==mode
r=subprocess.run(["/usr/sbin/runuser","-u","copypaste-db","--",str(p),"--version"],capture_output=True,text=True,check=True,env={"PATH":"/usr/bin:/bin","HOME":"/nonexistent","LANG":"C.UTF-8"})
print(json.dumps({"psql_version":r.stdout.strip(),"owned_copy_launcher_sha256":hashlib.sha256(text).hexdigest(),"existing_permissions_changed":False,"system_libraries_changed":False,"original_binary_retained":True}))
PY
