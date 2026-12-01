from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
import json,time,threading
ROOT=Path(__file__).resolve().parents[1]/"case-manager";base=ROOT/"app/.local/optimization172-preview"
class Handler(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=str(base/"dist")))
(base/"server.json").write_text(json.dumps({"port":server.server_address[1],"origin":"http://127.0.0.1:"+str(server.server_address[1]),"synthetic":True})+chr(10),encoding="utf-8")
print(json.dumps({"origin":"http://127.0.0.1:"+str(server.server_address[1]),"synthetic_only":True}),flush=True)
threading.Timer(600,server.shutdown).start();server.serve_forever()
