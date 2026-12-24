import json, sys, os, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
PORT=int(sys.argv[1]) if len(sys.argv)>1 else 18930
MODE=sys.argv[2] if len(sys.argv)>2 else 'stream'
LOG=os.environ.get('MOCK_LOG','/tmp/opencode/perf/mock.log')
class H(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(self,*a): pass
    def do_GET(self):
        if self.path.endswith('/models'):
            b=json.dumps({"data":[{"id":"mock-model"}]}).encode()
            self.send_response(200); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
        else: self.send_response(404); self.end_headers()
    def do_POST(self):
        n=int(self.headers.get('Content-Length','0')); raw=self.rfile.read(n)
        data=json.loads(raw or b'{}')
        msgs=data.get('messages',[])
        tool_msgs=sum(1 for m in msgs if m.get('role')=='tool')
        if tool_msgs < 3:
            # request a cheap tool call
            tool = ['list_directory','glob_files','grep_search'][tool_msgs%3]
            args = {'directory_path': os.getcwd()} if tool=='list_directory' else ({'pattern':'**/*.blood'} if tool=='glob_files' else {'pattern':'fn','directory_path':'/tmp/opencode/perf/sample'})
            tc=[{"id":f"call_{tool_msgs}","type":"function","function":{"name":tool,"arguments":json.dumps(args)}}]
            if data.get('stream'):
                self.send_response(200); self.send_header('Content-Type','text/event-stream'); self.send_header('Connection','close'); self.end_headers()
                for chunk in [
                    {"choices":[{"delta":{"tool_calls":[{"index":0,"id":f"call_{tool_msgs}","type":"function","function":{"name":tool,"arguments":""}}]}}]},
                    {"choices":[{"delta":{"tool_calls":[{"index":0,"function":{"arguments":json.dumps(args)}}]}}]},
                    {"choices":[{"delta":{},"finish_reason":"tool_calls"}],"usage":{"prompt_tokens":100,"completion_tokens":20}},
                ]:
                    self.wfile.write(("data: "+json.dumps(chunk)+"\n\n").encode())
                self.wfile.write(b"data: [DONE]\n\n"); self.wfile.flush()
            else:
                b=json.dumps({"choices":[{"message":{"role":"assistant","content":"","tool_calls":tc},"finish_reason":"tool_calls"}],"usage":{"prompt_tokens":100,"completion_tokens":20}}).encode()
                self.send_response(200); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
        else:
            text="All done. The benchmark mock completed successfully."
            if data.get('stream'):
                self.send_response(200); self.send_header('Content-Type','text/event-stream'); self.send_header('Connection','close'); self.end_headers()
                for piece in ["All done. ", "The benchmark mock ", "completed successfully."]:
                    self.wfile.write(("data: "+json.dumps({"choices":[{"delta":{"content":piece}}]})+"\n\n").encode())
                self.wfile.write(("data: "+json.dumps({"choices":[{"delta":{},"finish_reason":"stop"}],"usage":{"prompt_tokens":120,"completion_tokens":12}})+"\n\n").encode())
                self.wfile.write(b"data: [DONE]\n\n"); self.wfile.flush()
            else:
                b=json.dumps({"choices":[{"message":{"role":"assistant","content":text},"finish_reason":"stop"}],"usage":{"prompt_tokens":120,"completion_tokens":12}}).encode()
                self.send_response(200); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
ThreadingHTTPServer(('127.0.0.1',PORT),H).serve_forever()
