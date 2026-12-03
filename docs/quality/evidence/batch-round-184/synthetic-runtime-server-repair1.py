"""Owned184synthetic current-runtime read fixture; production is never contacted."""
from pathlib import Path
import http.server,json,threading,mimetypes,urllib.parse
R=Path(__file__).resolve().parents[1]/"case-manager";P=R/"app/.local/runtime184-preview-repair1";D=P/"dist";assert D.is_dir();condition=threading.Condition();mode="ready";writes=0
id=lambda n:"00000000-0000-4000-8000-"+str(n).zfill(12)
profiles=[{"id":id(1),"skill_id":"file-update","skill_version":"1.7.0","skill_sha256":"a"*64,"runtime_version":"1.0.0","configuration_sha256":"b"*64,"max_input_tokens":1000,"max_output_tokens":500,"max_tool_calls":10,"timeout_seconds":60}]
class Handler(http.server.BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def send(self,status,raw,kind="application/json; charset=utf-8"):
  self.send_response(status);self.send_header("Content-Type",kind);self.send_header("Content-Length",str(len(raw)));self.send_header("Cache-Control","no-store");self.end_headers()
  try:self.wfile.write(raw)
  except(BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
 def obj(self,status,value):self.send(status,json.dumps(value,ensure_ascii=False).encode())
 def do_POST(self):
  global mode,writes
  if self.path=="/__fixture/mode":
   try:v=json.loads(self.rfile.read(min(int(self.headers.get("Content-Length","0")),512)));value=v["mode"];assert value in("ready","hold","error","malformed","denied","unavailable")
   except Exception:self.obj(400,{"error":"fixture mode"});return
   with condition:mode=value;condition.notify_all()
   self.obj(200,{"mode":mode});return
  writes+=1;self.obj(409,{"error":{"code":"SYNTHETIC_NO_BUSINESS_WRITES","message":"合成核验不执行业务写入"},"meta":{"request_id":"synthetic184"}})
 def do_GET(self):
  path=urllib.parse.urlsplit(self.path).path
  if path=="/__fixture/status":self.obj(200,{"mode":mode,"business_writes":writes});return
  if path=="/v1/conversations/"+id(81)+"/runtime-options":
   with condition:condition.wait_for(lambda:mode!="hold",timeout=20);state=mode
   if state=="hold":self.obj(503,{"error":{"code":"FIXTURE_TIMEOUT","message":"合成配置读取尚未释放"},"meta":{"request_id":"synthetic184"}});return
   if state=="error":self.obj(403,{"error":{"code":"FORBIDDEN","message":"当前合成配置读取失败"},"meta":{"request_id":"synthetic184"}});return
   value={"available":True,"reason":None,"profiles":profiles}
   if state=="denied":value={"available":False,"reason":"RUN_NOT_ALLOWED","profiles":[]}
   if state=="unavailable":value={"available":False,"reason":"RUNTIME_UNAVAILABLE","profiles":[]}
   if state=="malformed":value={"available":True,"reason":None,"profiles":[{"id":"private-malformed-not-selectable"}]}
   self.obj(200,{"data":value});return
  if path=="/v1/conversations/"+id(81)+"/messages":self.obj(200,{"data":{"items":[],"next_cursor":None}});return
  if path.startswith("/v1/"):self.obj(404,{"error":{"code":"FIXTURE_ROUTE","message":"仅限合成runtime读取和消息路由"},"meta":{"request_id":"synthetic184"}});return
  target=D/("index.html"if path=="/"else path.lstrip("/"))
  if not target.is_file()or D.resolve()not in target.resolve().parents:self.send(404,b"Not found","text/plain");return
  self.send(200,target.read_bytes(),mimetypes.guess_type(target)[0]or"application/octet-stream")
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),Handler);v={"url":"http://127.0.0.1:"+str(server.server_port),"synthetic_only":True,"production_touched":False}
with(P/"server.json").open("x",encoding="utf-8")as out:json.dump(v,out)
print(json.dumps(v),flush=True);server.serve_forever()
