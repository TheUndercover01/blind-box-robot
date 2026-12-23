import sys,json
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from scene import Bad
def serve(S,port):
    class R(BaseHTTPRequestHandler):
        def do_POST(h):
            try: b=S.do(json.loads(h.rfile.read(int(h.headers["Content-Length"]))))
            except Bad as x: b=dict(error=str(x))
            except Exception as x: b=dict(error="internal error"); print(repr(x),file=sys.stderr,flush=True)
            h.send_response(200); h.end_headers(); h.wfile.write(json.dumps(b).encode())
        def log_message(h,*a): pass
    ThreadingHTTPServer(("127.0.0.1",port),R).serve_forever()
