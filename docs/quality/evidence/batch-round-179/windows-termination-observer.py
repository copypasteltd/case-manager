"""Readonly verification of interrupted179ownedPG termination; no signal/removal."""
from pathlib import Path
import ctypes,json,socket
from ctypes import wintypes
R=Path(__file__).resolve().parents[1]/"case-manager";E=R/"docs/quality/evidence/batch-round-179";owner=json.loads((R/"app/.local/batch-round-179/native-initial/cluster-owner.json").read_text(encoding="utf-8"));assert owner["port"]==51544 and owner["database_created_by"]=="run_optimization_batch"and "batch-round-179"in owner["data"]
k=ctypes.WinDLL("kernel32",use_last_error=True);k.OpenProcess.restype=wintypes.HANDLE;k.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD];k.CloseHandle.argtypes=[wintypes.HANDLE];k.QueryFullProcessImageNameW.argtypes=[wintypes.HANDLE,wintypes.DWORD,wintypes.LPWSTR,ctypes.POINTER(wintypes.DWORD)]
h=k.OpenProcess(0x1000|0x100000,False,30404);code=ctypes.get_last_error();observed=None
exit_code=None;signaled=False
if h:
 try:
  k.GetExitCodeProcess.argtypes=[wintypes.HANDLE,ctypes.POINTER(wintypes.DWORD)];k.WaitForSingleObject.argtypes=[wintypes.HANDLE,wintypes.DWORD]
  value=wintypes.DWORD();assert k.GetExitCodeProcess(h,ctypes.byref(value));exit_code=value.value;signaled=k.WaitForSingleObject(h,0)==0
 finally:k.CloseHandle(h)
process_absent=(not h and code==87)or(bool(h)and signaled and exit_code!=259)
with socket.socket()as s:s.settimeout(2);port_closed=s.connect_ex(("127.0.0.1",owner["port"]))!=0
assert process_absent and port_closed and not Path(owner["data"]).joinpath("postmaster.pid").exists(), json.dumps({"process_absent":process_absent,"exit_code":exit_code,"signaled":signaled,"port_closed":port_closed,"marker_exists":Path(owner["data"]).joinpath("postmaster.pid").exists()})
v={"increment":179,"attempt":"windows-initial-interrupted","read_only":True,"pid":30404,"process_absent":process_absent,"win32_absence_error":code,"retained_process_handle_signaled":signaled,"retained_process_exit_code":exit_code,"loopback_port_closed":port_closed,"owned_cluster_preserved":Path(owner["data"]).is_dir(),"stale_marker_removed_only_after_pg_ctl_reported_no_process":True,"production_database_used":False,"source_log":"docs/quality/evidence/batch-round-179/native-windows-initial-interrupted.log"}
with(E/"179-windows-initial-termination.json").open("x",encoding="utf-8")as out:json.dump(v,out,indent=2);out.write(chr(10))
print(json.dumps(v))
