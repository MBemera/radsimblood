#!/usr/bin/env python3
"""Local mock OpenAI-compatible HTTP server for radsim-blood E2E testing.

Turn 1: responds with a tool_call (write_file or read_file)
Turn 2 (after receiving role="tool"): responds with a final assistant answer.
Supports both SSE streaming (`stream: true`) and plain JSON (`stream: false`).
"""

import http.server
import json
import sys


class MockOpenAIHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8")
        req = json.loads(raw)
        messages = req.get("messages", [])
        stream = bool(req.get("stream", False))

        has_tool_result = any(m.get("role") == "tool" for m in messages)

        if not has_tool_result:
            # Turn 1: request a read_file tool call on RADSIM_SYSTEM_PROMPT.txt
            if stream:
                self._send_sse([
                    {"choices": [{"delta": {"tool_calls": [{"index": 0, "id": "call_e2e_1", "function": {"name": "read_file", "arguments": "{\"file_path\":"}}]}, "finish_reason": None}]},
                    {"choices": [{"delta": {"tool_calls": [{"index": 0, "function": {"arguments": "\"RADSIM_SYSTEM_PROMPT.txt\"}"}}]}, "finish_reason": "tool_calls"}], "usage": {"prompt_tokens": 120, "completion_tokens": 18}},
                ])
            else:
                self._send_json({
                    "choices": [{
                        "finish_reason": "tool_calls",
                        "message": {
                            "role": "assistant",
                            "content": "",
                            "tool_calls": [{
                                "id": "call_e2e_1",
                                "type": "function",
                                "function": {
                                    "name": "read_file",
                                    "arguments": json.dumps({"file_path": "RADSIM_SYSTEM_PROMPT.txt"}),
                                },
                            }],
                        },
                    }],
                    "usage": {"prompt_tokens": 120, "completion_tokens": 18},
                })
        else:
            tool_msg = next((m.get("content", "") for m in reversed(messages) if m.get("role") == "tool"), "")
            summary = f"E2E_OK: read_file returned {len(tool_msg)} chars (contains radsim/prompts.py: {'radsim/prompts.py' in tool_msg})."
            if stream:
                mid = len(summary) // 2
                self._send_sse([
                    {"choices": [{"delta": {"content": summary[:mid]}, "finish_reason": None}]},
                    {"choices": [{"delta": {"content": summary[mid:]}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 200, "completion_tokens": 24}},
                ])
            else:
                self._send_json({
                    "choices": [{
                        "finish_reason": "stop",
                        "message": {"role": "assistant", "content": summary},
                    }],
                    "usage": {"prompt_tokens": 200, "completion_tokens": 24},
                })

    def _send_json(self, obj):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_sse(self, events):
        lines = []
        for ev in events:
            lines.append(f"data: {json.dumps(ev)}\n\n")
        lines.append("data: [DONE]\n\n")
        body = "".join(lines).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 18923
    server = http.server.HTTPServer(("127.0.0.1", port), MockOpenAIHandler)
    print(f"MOCK_READY http://127.0.0.1:{port}/v1", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
