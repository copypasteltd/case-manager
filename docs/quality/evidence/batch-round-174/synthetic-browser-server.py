"""Loopback-only synthetic API serving actual174Weblists, never production records."""
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from urllib.parse import urlsplit,parse_qs
import json,threading
ROOT=Path(__file__).resolve().parents[1]/"case-manager";BASE=ROOT/"app/.local/navigation174-preview"
def uid(n):return"00000000-0000-4000-8000-"+str(n).zfill(12)
ME={"user":{"id":uid(1),"display_name":"合成用户"},"authorization_version":7,"actions":["project.read","request.read"],"session_expires_at":"2099-01-01T00:00:00Z"}
class Handler(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
 def json(self,value,status=200):
  raw=json.dumps(value,ensure_ascii=False).encode();self.send_response(status);self.send_header("Content-Type","application/json; charset=utf-8");self.send_header("Cache-Control","no-store");self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)
 def do_GET(self):
  u=urlsplit(self.path);q=parse_qs(u.query)
  if u.path=="/__fixture/control":self.server.denied=q.get("deny",["0"])[0]=="1";return self.json({"synthetic":True,"denied":self.server.denied})
  if u.path.startswith("/v1/"):
   self.server.requests.append({"path":u.path,"query":u.query})
   if u.path=="/v1/me":return self.json({"data":ME})
   if self.server.denied:return self.json({"error":{"code":"SYNTHETIC_DENIED","message":"合成读取失败，请刷新核对。"}},403)
   if u.path in("/v1/projects","/v1/requests"):
    kind=u.path.rsplit("/",1)[1];page=int(q.get("cursor",["0"])[0] or 0);state=q.get("state",["draft"])[0]or"draft";items=[]
    for i in range(20):
     n=page*20+i+1;items.append({"id":uid(100+n),"name":"合成项目"+str(n),"project_no":"SYN-"+str(n),"title":"合成申请"+str(n),"state":state,"classification":"internal","scope":"仅用于174导航检查","type":"internal","version":1,"payload":{"kind":"change"},"due_date":None,"updated_at":"2026-01-01T00:00:00Z"})
    return self.json({"data":{"items":items,"next_cursor":str(page+1)if page<2 else None}})
   return self.json({"error":{"code":"SYNTHETIC_DETAIL_UNKNOWN","message":"合成详情未配置；仍可使用准确列表返回入口。"}},403)
  if u.path=="/__fixture/requests":return self.json({"synthetic":True,"requests":self.server.requests})
  if not Path(BASE/"dist"/u.path.lstrip("/")).is_file():self.path="/index.html"
  return super().do_GET()
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=str(BASE/"dist")));server.denied=False;server.requests=[]
(BASE/"server.json").write_text(json.dumps({"origin":"http://127.0.0.1:"+str(server.server_address[1]),"synthetic":True})+chr(10),encoding="utf-8")
print(json.dumps({"origin":"http://127.0.0.1:"+str(server.server_address[1]),"synthetic_only":True}),flush=True);threading.Timer(900,server.shutdown).start();server.serve_forever()
