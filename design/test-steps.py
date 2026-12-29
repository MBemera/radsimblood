"""Exercise both trace states in a PTY with a local SSE server and temporary HOME."""

import json
import os
import pathlib
import pty
import re
import select
import tempfile
import termios
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()

        def emit(delta, stop=None):
            msg = {
                "choices": [{"delta": delta, "finish_reason": stop}],
                "usage": {"prompt_tokens": 2000, "completion_tokens": 40},
            }
            self.wfile.write(("data: " + json.dumps(msg) + "\n\n").encode())
            self.wfile.flush()
            time.sleep(0.11)

        if req["messages"][-1]["role"] == "user":
            for bit in ["sample", " trace", "\nnext line"]:
                emit({"reasoning": bit})
            for i, k in enumerate(["list_directory", "todo_read"]):
                emit(
                    {
                        "tool_calls": [
                            {
                                "index": i,
                                "id": f"call{i}",
                                "type": "function",
                                "function": {"name": k, "arguments": "{}"},
                            }
                        ]
                    }
                )
            emit({}, "tool_calls")
        else:
            for bit in [
                "<thi",
                "nking>\n",
                "private marker",
                "</thin",
                "king>",
                "Tests ",
                "finished.",
            ]:
                emit({"content": bit})
            emit({}, "stop")
        self.wfile.write(b"data: [DONE]\n\n")


srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
exe = str(pathlib.Path(__file__).resolve().parents[1] / "blood/bin/radsim-blood")
for opened in [False, True]:
    with tempfile.TemporaryDirectory() as home:
        d = pathlib.Path(home) / ".radsim"
        d.mkdir()
        (d / "settings.json").write_text(
            json.dumps(
                {
                    "agent_font_style": "off",
                    "animation_level": "off",
                    "show_reasoning": opened,
                }
            )
        )
        pid, fd = pty.fork()
        if not pid:
            termios.tcsetwinsize(0, (30, 95))
            os.chdir(home)
            os.execve(
                exe,
                [
                    exe,
                    "--skip-onboarding",
                    "--provider",
                    "openrouter",
                    "--model",
                    "sample/model",
                    "--api-key",
                    "mock-key",
                ],
                {
                    "PATH": os.environ["PATH"],
                    "HOME": home,
                    "PWD": home,
                    "TERM": "xterm-256color",
                    "RADSIM_BASE_URL": f"http://127.0.0.1:{srv.server_port}/v1",
                },
            )

        def read(fd=fd):
            data = b""
            while select.select([fd], [], [], 6)[0]:
                chunk = os.read(fd, 32768)
                if not chunk:
                    break
                data += chunk
                if "❯".encode() in data:
                    break
            return re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]", "", data.decode(errors="replace"))

        try:
            read()
            time.sleep(0.1)
            os.write(fd, b"test\r")
            s = read()
            print("Testing Steps with traces", "open" if opened else "folded")
            assert (
                "Tests finished." in s
                and "tok/s" in s
                and "list_directory" in s
                and "todo_read" in s
            )
            assert "│ \r\n" not in s
            assert ("private marker" in s) == opened and ("sample trace" in s) == opened
            assert ("▾" if opened else "▸") in s and "├" in s and "└" in s
            os.write(fd, b"/exit\r")
            time.sleep(0.1)
        finally:
            os.close(fd)
            os.waitpid(pid, 0)
srv.shutdown()
