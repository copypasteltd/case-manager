"""Owned synthetic182HTTPfixture/staticpreview; no production connections."""
from pathlib import Path
import http.server,json,threading,mimetypes,urllib.parse
R=Path(__file__).resolve().parents[1]/"case-manager";P=R/"app/.local/read-feedback182-preview-repair1";D=P/"dist";assert D.is_dir();condition=threading.Condition();mode="ready";writes=0
query={"kind":"incurred","from":"2026-12-01","to":"2027-01-01","currency":"","category":"","q":"","project_id":None,"company_only":False,"supplier_id":None,"owner_id":None}
id=lambda n:"00000000-0000-4000-8000-"+str(n).zfill(12)
def exports():
 return [{"id":id(i+2),"job_id":id(i+20),"state":s,"filters":query,"attempt":1,"can_download":s=="succeeded","can_cancel":s in("queued","running","retry_wait"),"csv_sha256":"a"*64 if s=="succeeded"else None,"csv_bytes":11 if s=="succeeded"else None,"row_count":1 if s=="succeeded"else None,"as_of":"2026-12-01T00:00:00Z"if s=="succeeded"else None,"created_at":"2026-12-01T00:00:00Z","expires_at":"2026-12-02T00:00:00Z","error_code":None}for i,s in enumerate(("queued","running","retry_wait","succeeded","dead","cancelled","expired"))]
class Handler(http.server.BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def send(self,status,raw,kind="application/json; charset=utf-8"):
  self.send_response(status);self.send_header("Content-Type",kind);self.send_header("Content-Length",str(len(raw)));self.send_header("Cache-Control","no-store");self.end_headers()
  try:self.wfile.write(raw)
  except(BrokenPipeError,ConnectionResetError):pass
 def obj(self,status,v):self.send(status,json.dumps(v,ensure_ascii=False).encode())
 def do_POST(self):
  global mode,writes
  if self.path=="/__fixture/mode":
   try:v=json.loads(self.rfile.read(min(int(self.headers.get("Content-Length","0")),512)));value=v["mode"];assert value in("ready","hold","error","empty")
   except Exception:self.obj(400,{"error":"fixture mode"});return
   with condition:mode=value;condition.notify_all()
   self.obj(200,{"mode":mode});return
  writes+=1;self.obj(409,{"error":{"code":"SYNTHETIC_NO_BUSINESS_WRITES","message":"合成核验不执行业务写入"}})
 def do_GET(self):
  path=urllib.parse.urlsplit(self.path).path
  if path=="/__fixture/status":self.obj(200,{"mode":mode,"business_writes":writes});return
  if path.startswith("/v1/"):
   with condition:
    condition.wait_for(lambda:mode!="hold",timeout=20);state=mode
   if state=="hold":self.obj(503,{"error":{"code":"FIXTURE_TIMEOUT","message":"合成读取尚未释放"}});return
   if state=="error":self.obj(403,{"error":{"code":"FORBIDDEN","message":"当前合成资料无权读取"},"meta":{"request_id":"synthetic182"}});return
   if path=="/v1/finance/report-exports":self.obj(200,{"data":{"items":[] if state=="empty"else exports(),"next_cursor":None}});return
   if path=="/v1/dashboard/work-items/my_tasks":
    row={"id":id(2),"project_id":id(1),"title":"182合成当前任务","version":3,"revision_id":None,"related_id":None,"state":"in_progress","due_on":"2026-12-04","updated_at":"2026-12-01T00:00:00Z"}
    self.obj(200,{"data":{"kind":"my_tasks","scope":"my_readable_inventory","as_of":"2026-12-01T00:00:00Z","basis_sha256":"a"*64,"count":0 if state=="empty"else 1,"next_cursor":None,"items":[]if state=="empty"else[row]}});return
   self.obj(404,{"error":{"code":"FIXTURE_ROUTE","message":"仅限合成只读路由"}});return
  target=D/("index.html"if path=="/"else path.lstrip("/"))
  if not target.is_file()or D.resolve()not in target.resolve().parents:self.send(404,b"Not found","text/plain");return
  self.send(200,target.read_bytes(),mimetypes.guess_type(target)[0]or"application/octet-stream")
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),Handler);v={"url":"http://127.0.0.1:"+str(server.server_port),"synthetic_only":True,"production_touched":False}
with(P/"server.json").open("x",encoding="utf-8")as f:json.dump(v,f)
print(json.dumps(v),flush=True);server.serve_forever()
